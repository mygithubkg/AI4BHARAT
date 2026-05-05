import os
import json
import io
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import boto3
from pypdf import PdfReader
from dotenv import load_dotenv

# Load AWS credentials from .env
load_dotenv()

app = FastAPI(title="NyaayaSetu API - Bedrock Edition")

# Essential for the React frontend (M2) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the AWS Bedrock client
try:
    aws_key = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("AWS_ACCESS_KEY")
    aws_secret = os.environ.get("AWS_SECRET_ACCESS_KEY")
    aws_region = os.environ.get("AWS_DEFAULT_REGION", "ap-south-1")

    if not aws_key or not aws_secret:
        print("CRITICAL: AWS Credentials missing from .env")
        bedrock_client = None
    else:
        bedrock_client = boto3.client(
            service_name='bedrock-runtime',
            region_name=aws_region,
            aws_access_key_id=aws_key,
            aws_secret_access_key=aws_secret
        )
except Exception as e:
    print(f"Failed to initialize Bedrock Client: {e}")
    bedrock_client = None

# Reverting to Claude 3 Sonnet (3.0) which is standard in Mumbai.
# If you want 3.5, you MUST enable it in the AWS Console -> Bedrock -> Model Access first.
MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"

# The exact JSON contract your M2 and M3 team members are expecting
SYSTEM_PROMPT = """
You are a highly precise legal extraction AI. Your task is to extract directives from the provided Karnataka High Court judgment.
You MUST return ONLY a raw JSON object matching this exact schema. Do not include any conversational text, and do not wrap the output in markdown blocks (no ```json).

{
  "case_id": "string",
  "case_number": "string",
  "court": "Karnataka High Court",
  "date_of_order": "YYYY-MM-DD",
  "disposal_type": "string",
  "parties": { "petitioner": "string", "respondent": "string" },
  "directives": [
    {
      "id": integer,
      "action_required": "Compliance" | "Appeal consideration" | "Seek clarification" | "No action",
      "directive_text": "string",
      "responsible_party": "string",
      "timeline_explicit": "string",
      "deadline_date": "YYYY-MM-DD",
      "appeal_deadline": "YYYY-MM-DD",
      "page_number": integer,
      "paragraph_index": integer,
      "confidence": "high" | "medium" | "low",
      "ambiguity_flags": ["string"]
    }
  ]
}
"""

@app.post("/extract")
async def extract_judgment(file: UploadFile = File(...)):
    # Case-insensitive check for PDF extensions
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Must be a PDF file")

    try:
        # 1. Read the PDF entirely in memory (fast and efficient)
        pdf_bytes = await file.read()
        reader = PdfReader(io.BytesIO(pdf_bytes))
        
        extracted_text = ""
        for i, page in enumerate(reader.pages):
            # Inject page numbers so Claude knows what to map to the "page_number" JSON field
            extracted_text += f"\n--- PAGE {i + 1} ---\n"
            text = page.extract_text()
            if text:
                extracted_text += text

        if not extracted_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from this PDF. It might be entirely scanned images.")

        # 2. Call AWS Bedrock using the Converse API
        if not bedrock_client:
            raise HTTPException(status_code=500, detail="Bedrock client not initialized. Check server logs.")

        print("Sending to Bedrock...")
        response = bedrock_client.converse(
            modelId=MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": [{"text": f"Extract the data from this judgment:\n\n{extracted_text}"}]
                }
            ],
            system=[{"text": SYSTEM_PROMPT}],
            inferenceConfig={
                "temperature": 0.1, # Extremely low temperature forces strict JSON adherence
                "maxTokens": 4000
            }
        )

        # 3. Parse the output
        raw_output = response['output']['message']['content'][0]['text']
        
        # Claude sometimes still wraps in markdown despite being told not to. This strips it.
        if raw_output.strip().startswith("```json"):
            raw_output = raw_output.replace("```json\n", "").replace("```json", "").replace("\n```", "").replace("```", "")
            
        parsed_json = json.loads(raw_output.strip())
        return parsed_json

    except json.JSONDecodeError as e:
        print(f"Raw Output causing error:\n{raw_output}")
        raise HTTPException(status_code=500, detail="Bedrock failed to return valid JSON.")
    except Exception as e:
        print(f"Error during extraction: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/case/{case_id}")
async def get_case_stub(case_id: str):
    # Quick stub for M2 to test their React frontend against
    return {"message": f"Case {case_id} endpoint is active."}