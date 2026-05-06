import os

files = {
    "requirements.txt": """fastapi==0.111.0
uvicorn[standard]==0.29.0
gunicorn==22.0.0
python-multipart==0.0.9
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
pydantic==2.7.1
pydantic-settings==2.3.0
motor==3.4.0
pymongo==4.7.2
boto3==1.34.110
google-generativeai==0.7.2
langchain-community==0.2.4
langchain==0.2.5
pypdf==4.2.0
pdf2image==1.17.0
pytesseract==0.3.10
Pillow==10.3.0
sentence-transformers==3.0.1
torch==2.3.0+cpu
numpy==1.26.4
python-dotenv==1.0.1
httpx==0.27.0
pytest==8.2.2
pytest-asyncio==0.23.7
""",
    "app/__init__.py": "",
    "app/core/__init__.py": "",
    "app/core/security.py": """from datetime import datetime, timedelta, timezone
from typing import Optional, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.core.config import settings
from pydantic import BaseModel

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class TokenData(BaseModel):
    user_id: str

def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_token_expire_days)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

def decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return TokenData(user_id=user_id)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
""",
    "app/core/dependencies.py": """from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.db.mongodb import get_database
from app.core.security import decode_token
from app.models.user import UserInDB
from app.db.collections import USERS
from bson import ObjectId

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")

async def get_db():
    yield get_database()

async def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)) -> UserInDB:
    token_data = decode_token(token)
    user_dict = await db[USERS].find_one({"_id": ObjectId(token_data.user_id)})
    if not user_dict:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user_dict.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")
    return UserInDB(**user_dict)

def require_role(*roles: str):
    def role_checker(current_user: UserInDB = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient privileges")
        return current_user
    return role_checker
""",
    "app/core/exceptions.py": """from fastapi import Request, status
from fastapi.responses import JSONResponse

class NyaayaException(Exception):
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500, detail: dict = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.detail = detail or {}

async def nyaaya_exception_handler(request: Request, exc: NyaayaException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail
            }
        }
    )
""",
    "app/db/__init__.py": "",
    "app/models/__init__.py": "",
    "app/models/user.py": """from pydantic import BaseModel, EmailStr, Field
from pydantic.functional_validators import BeforeValidator
from typing import Optional, Annotated
from datetime import datetime
from enum import Enum

PyObjectId = Annotated[str, BeforeValidator(str)]

class Role(str, Enum):
    ADMIN = "admin"
    LEGAL_OFFICER = "legal_officer"
    DEPT_HEAD = "dept_head"
    VERIFIER = "verifier"

class UserInDB(BaseModel):
    id: PyObjectId = Field(alias="_id")
    email: EmailStr
    hashed_password: str
    full_name: str
    role: Role
    department: Optional[str]
    is_active: bool = True
    created_at: datetime
""",
    "app/models/case.py": """from pydantic import BaseModel, Field
from typing import Optional, Annotated
from datetime import datetime, date
from pydantic.functional_validators import BeforeValidator
from enum import Enum

PyObjectId = Annotated[str, BeforeValidator(str)]

class CaseStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTION_COMPLETE = "extraction_complete"
    IN_VERIFICATION = "in_verification"
    VERIFIED = "verified"
    FAILED = "failed"

class NatureOfDisposal(str, Enum):
    ALLOWED = "allowed"
    DISMISSED = "dismissed"
    DISPOSED_WITH_DIRECTIONS = "disposed_with_directions"
    REMANDED = "remanded"

class CaseDocument(BaseModel):
    id: PyObjectId = Field(default_factory=lambda: str(ObjectId()), alias="_id")
    case_number: str = ""
    court: str = ""
    bench: Optional[str] = None
    petitioner: str = ""
    respondent: str = ""
    order_date: Optional[date] = None
    nature_of_disposal: Optional[NatureOfDisposal] = None
    subject_matter: Optional[str] = None
    status: CaseStatus = CaseStatus.UPLOADED
    pdf_r2_key: str
    pdf_r2_url: Optional[str] = None
    ocr_applied: bool = False
    ocr_confidence_avg: Optional[float] = None
    pipeline_stage: int = 0
    uploaded_by: PyObjectId
    assigned_verifier: Optional[PyObjectId] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    directive_count: int = 0
    verified_directive_count: int = 0
""",
    "app/models/directive.py": """from pydantic import BaseModel, Field
from typing import Optional, List, Annotated
from datetime import datetime, date
from pydantic.functional_validators import BeforeValidator
from enum import Enum

PyObjectId = Annotated[str, BeforeValidator(str)]

class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class VerificationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    EDITED = "edited"
    REJECTED = "rejected"
    FLAGGED_FOR_LEGAL = "flagged_for_legal"

class DirectiveDocument(BaseModel):
    id: PyObjectId = Field(default_factory=lambda: str(ObjectId()), alias="_id")
    case_id: PyObjectId
    sequence_number: int
    directive_text: str
    responsible_department: Optional[str]
    responsible_designation: Optional[str]
    department_requires_designation: bool = False
    timeline_explicit: Optional[str] = None
    timeline_days: Optional[int] = None
    deadline_date: Optional[date] = None
    deadline_source: Optional[str] = None
    deadline_is_ambiguous: bool = False
    ambiguous_phrases: List[str] = []
    source_paragraph: str
    source_page: Optional[int] = None
    source_paragraph_index: Optional[int] = None
    confidence_level: ConfidenceLevel
    ocr_confidence: Optional[float] = None
    verification_status: VerificationStatus = VerificationStatus.PENDING
    verified_by: Optional[PyObjectId] = None
    verified_at: Optional[datetime] = None
    edit_reason: Optional[str] = None
    edit_history: List[dict] = []
    appeal_window_lpa_days: int = 30
    appeal_window_slp_days: int = 90
    appeal_deadline_lpa: Optional[date] = None
    appeal_deadline_slp: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
""",
    "app/models/audit.py": """from pydantic import BaseModel, Field
from typing import Optional, Annotated
from datetime import datetime
from pydantic.functional_validators import BeforeValidator
from enum import Enum

PyObjectId = Annotated[str, BeforeValidator(str)]

class AuditAction(str, Enum):
    UPLOAD = "upload"
    EXTRACTION_COMPLETE = "extraction_complete"
    DIRECTIVE_APPROVED = "directive_approved"
    DIRECTIVE_EDITED = "directive_edited"
    DIRECTIVE_REJECTED = "directive_rejected"
    DIRECTIVE_FLAGGED = "directive_flagged"
    BULK_APPROVED = "bulk_approved"
    CASE_STATUS_CHANGED = "case_status_changed"
    PDF_ACCESSED = "pdf_accessed"

class AuditEntry(BaseModel):
    id: PyObjectId = Field(alias="_id")
    timestamp: datetime
    user_id: PyObjectId
    user_email: str
    user_role: str
    action: AuditAction
    case_id: Optional[PyObjectId] = None
    case_number: Optional[str] = None
    directive_id: Optional[PyObjectId] = None
    detail: dict = {}
    ip_address: Optional[str] = None
""",
    "app/models/chunk.py": """from pydantic import BaseModel, Field
from typing import Optional, Annotated
from datetime import datetime
from pydantic.functional_validators import BeforeValidator

PyObjectId = Annotated[str, BeforeValidator(str)]

class ChunkDocument(BaseModel):
    id: PyObjectId = Field(alias="_id")
    case_id: PyObjectId
    chunk_text: str
    embedding: list[float]
    page_number: Optional[int]
    paragraph_index: Optional[int]
    created_at: datetime = Field(default_factory=datetime.utcnow)
""",
    "app/schemas/__init__.py": "",
    "app/schemas/auth.py": """from pydantic import BaseModel, EmailStr

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
""",
    "app/schemas/directive.py": """from pydantic import BaseModel
from typing import Optional
from app.models.directive import VerificationStatus, ConfidenceLevel
from datetime import date

class VerificationAction(BaseModel):
    action: str
    edit_directive_text: Optional[str] = None
    edit_responsible_department: Optional[str] = None
    edit_deadline_date: Optional[date] = None
    edit_reason: Optional[str] = None
    flag_note: Optional[str] = None

class BulkApproveRequest(BaseModel):
    case_id: str
""",
    "app/schemas/ingest.py": """from pydantic import BaseModel

class IngestResponse(BaseModel):
    case_id: str
    status: str
    message: str
""",
    "app/schemas/case.py": "",
    "app/schemas/audit.py": "",
    "app/services/__init__.py": "",
    "app/services/pdf_loader.py": """import os
import pytesseract
from pdf2image import convert_from_path
from pdf2image.exceptions import PDFInfoNotInstalledError
from langchain_community.document_loaders import PyPDFLoader
from typing import List

class PDFLoadResult:
    def __init__(self, pages: List[str], ocr_applied: bool, ocr_confidence_scores: List[float], low_confidence_pages: List[int], total_pages: int):
        self.pages = pages
        self.ocr_applied = ocr_applied
        self.ocr_confidence_scores = ocr_confidence_scores
        self.low_confidence_pages = low_confidence_pages
        self.total_pages = total_pages

async def load_pdf(file_path: str) -> PDFLoadResult:
    try:
        loader = PyPDFLoader(file_path)
        docs = loader.load()
        if not docs:
            raise ValueError("No pages found")
            
        text_yield = sum(len(d.page_content) for d in docs) / len(docs)
        if text_yield > 100:
            return PDFLoadResult([d.page_content for d in docs], False, [], [], len(docs))
    except Exception:
        pass

    try:
        images = convert_from_path(file_path, dpi=300, fmt='JPEG', thread_count=2)
    except PDFInfoNotInstalledError as e:
        raise RuntimeError(f"poppler-utils not installed. Required for pdf2image: {str(e)}")
        
    pages = []
    ocr_confidence_scores = []
    low_confidence_pages = []
    
    for i, img in enumerate(images):
        try:
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config='--oem 3 --psm 6', lang='eng')
            confidences = [int(conf) for conf, text in zip(data['conf'], data['text']) if conf != '-1' and text.strip()]
            page_text = " ".join([text for text in data['text'] if text.strip()])
            
            avg_conf = sum(confidences) / len(confidences) if confidences else 0
            avg_conf_float = avg_conf / 100.0
            
            pages.append(page_text)
            ocr_confidence_scores.append(avg_conf_float)
            if avg_conf_float < 0.6:
                low_confidence_pages.append(i)
                
        except pytesseract.TesseractNotFoundError as e:
            raise RuntimeError(f"tesseract-ocr not installed. Required for pytesseract: {str(e)}")
            
    return PDFLoadResult(pages, True, ocr_confidence_scores, low_confidence_pages, len(images))

# USAGE EXAMPLE: 
# from app.services.pdf_loader import load_pdf
# result = await load_pdf("/tmp/my.pdf")
""",
    "app/services/ocr_service.py": "",
    "app/services/chunker.py": """from langchain.text_splitter import RecursiveCharacterTextSplitter
from typing import List

class ChunkResult:
    def __init__(self, chunk_text: str, page_number: int, paragraph_index: int, char_start: int, char_end: int):
        self.chunk_text = chunk_text
        self.page_number = page_number
        self.paragraph_index = paragraph_index
        self.char_start = char_start
        self.char_end = char_end

def chunk_pages(pages: List[str]) -> List[ChunkResult]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\\n\\n", "\\n", ".", " "]
    )
    chunks = []
    for page_num, page_text in enumerate(pages):
        page_chunks = splitter.split_text(page_text)
        for i, text in enumerate(page_chunks):
            chunks.append(ChunkResult(text, page_num + 1, i, 0, len(text)))
    return chunks

# USAGE EXAMPLE:
# chunks = chunk_pages(result.pages)
""",
    "app/services/embedder.py": """from sentence_transformers import SentenceTransformer
from typing import List, Optional

class EmbedderService:
    _instance: Optional['EmbedderService'] = None
    _model: Optional[SentenceTransformer] = None

    @classmethod
    def get_instance(cls) -> 'EmbedderService':
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._model = SentenceTransformer('all-MiniLM-L6-v2')
        return cls._instance

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not self._model: return []
        embeddings = self._model.encode(texts, batch_size=32, show_progress_bar=False)
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        if not self._model: return []
        return self._model.encode([query])[0].tolist()

# USAGE EXAMPLE:
# embedder = EmbedderService.get_instance()
# vectors = embedder.embed_texts(["some text"])
""",
    "app/services/vector_store.py": """from typing import List
from app.services.chunker import ChunkResult
from app.db.collections import CHUNKS
from bson import ObjectId
from datetime import datetime

async def upsert_chunks(db, case_id: str, chunks: List[ChunkResult], embeddings: List[List[float]]) -> None:
    docs = []
    for chunk, emb in zip(chunks, embeddings):
        docs.append({
            "case_id": ObjectId(case_id),
            "chunk_text": chunk.chunk_text,
            "embedding": emb,
            "page_number": chunk.page_number,
            "paragraph_index": chunk.paragraph_index,
            "created_at": datetime.utcnow()
        })
    if docs:
        await db[CHUNKS].insert_many(docs)

async def similarity_search(db, query_embedding: List[float], case_id: str, top_k: int = 5) -> List[dict]:
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 100,
                "limit": top_k,
                "filter": {"case_id": ObjectId(case_id)}
            }
        },
        {
            "$project": {
                "chunk_text": 1,
                "page_number": 1,
                "paragraph_index": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]
    return await db[CHUNKS].aggregate(pipeline).to_list(length=top_k)

# USAGE EXAMPLE:
# await upsert_chunks(db, case_id, chunks, embeddings)
""",
    "app/services/gemini_extractor.py": """import google.generativeai as genai
import asyncio
import time
import json
from app.core.config import settings

EXTRACTION_PROMPT = \"\"\"
You are a legal analyst extracting structured information from Indian court judgments.
Analyze the following court judgment text and extract ALL directives/orders.

Return ONLY valid JSON matching this exact schema (no markdown, no explanation):
{
  "case_identity": {
    "case_number": "string",
    "court": "string", 
    "bench": "string or null",
    "petitioner": "string",
    "respondent": "string",
    "order_date": "YYYY-MM-DD or null",
    "nature_of_disposal": "allowed|dismissed|disposed_with_directions|remanded|null",
    "subject_matter": "brief description in 10 words or less"
  },
  "directives": [
    {
      "sequence_number": 1,
      "directive_text": "full text of the directive",
      "responsible_department": "department name or null",
      "responsible_designation": "designation if named or null",
      "department_requires_designation": true,
      "timeline_explicit": "exact text from judgment or null",
      "timeline_days": 30,
      "source_paragraph": "the paragraph this was extracted from",
      "source_page": 2,
      "ambiguous_phrases": ["list", "of", "flagged", "phrases"],
      "confidence": "high|medium|low",
      "confidence_reason": "brief reason for confidence level"
    }
  ]
}

Rules:
- Extract EVERY directive, order, or compliance requirement. Miss nothing.
- If a directive mentions a specific department, extract it.
- If the timeline uses Indian legal boilerplate ("as per rules", 
  "within the prescribed period", "appropriate authority"), 
  add the phrase to ambiguous_phrases and set timeline_days to null.
- Standard timelines to parse: "four weeks" = 28, "six weeks" = 42, 
  "three months" = 90, "one year" = 365.
- Confidence HIGH: directive is explicit, direct, unambiguous.
  Confidence MEDIUM: directive involves conditional language or requires interpretation.
  Confidence LOW: OCR artifacts present, or conflicting directives.
- Always return valid JSON. If you cannot extract something, use null.

JUDGMENT TEXT:
{text}
\"\"\"

class GeminiExtractor:
    def __init__(self):
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel(settings.gemini_model)
        self._last_call: float = 0
        self._min_interval: float = 4.1  # 15 rpm = 1 call per 4 seconds

    async def extract(self, text: str) -> dict:
        prompt = EXTRACTION_PROMPT.replace("{text}", text[:30000])
        response_text = await self._call_with_rate_limit(prompt)
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            cleaned = response_text.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)

    async def _call_with_rate_limit(self, prompt: str) -> str:
        now = time.time()
        elapsed = now - self._last_call
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)
        self._last_call = time.time()
        response = await asyncio.to_thread(self.model.generate_content, prompt)
        return response.text

# USAGE EXAMPLE:
# extractor = GeminiExtractor()
# result = await extractor.extract(text)
""",
    "app/services/deadline_calculator.py": """from datetime import date, timedelta
from typing import Tuple

def calculate_appeal_windows(order_date: date) -> Tuple[date, str, date, str]:
    lpa_deadline = order_date + timedelta(days=30)
    lpa_source = "Order XIV Rule 1, Letters Patent / Section 4 High Court Act"
    slp_deadline = order_date + timedelta(days=90)
    slp_source = "Article 116, Schedule I, Limitation Act 1963"
    return lpa_deadline, lpa_source, slp_deadline, slp_source

def calculate_directive_deadline(order_date: date, timeline_days: int) -> date:
    return order_date + timedelta(days=timeline_days)

def parse_timeline_text(text: str):
    return None

def get_days_remaining(deadline: date) -> int:
    return (deadline - date.today()).days
""",
    "app/services/r2_storage.py": """import boto3
from app.core.config import settings

class R2Client:
    def __init__(self):
        self.s3_client = boto3.client(
            service_name="s3",
            endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            region_name="auto",
        )

    def upload_pdf(self, local_path: str, object_key: str) -> str:
        self.s3_client.upload_file(local_path, settings.r2_bucket_name, object_key, ExtraArgs={'ContentType': 'application/pdf'})
        return object_key

    def generate_presigned_url(self, object_key: str, expires_in: int = 3600) -> str:
        return self.s3_client.generate_presigned_url('get_object', Params={'Bucket': settings.r2_bucket_name, 'Key': object_key}, ExpiresIn=expires_in)

# USAGE EXAMPLE:
# r2 = R2Client()
# key = r2.upload_pdf("/tmp/file.pdf", "judgments/case_1/f.pdf")
""",
    "app/services/pipeline.py": """import traceback
from bson import ObjectId
from app.db.collections import CASES, DIRECTIVES
from app.services.pdf_loader import load_pdf
from app.services.chunker import chunk_pages
from app.services.embedder import EmbedderService
from app.services.vector_store import upsert_chunks
from app.services.gemini_extractor import GeminiExtractor
from app.services.deadline_calculator import calculate_appeal_windows, calculate_directive_deadline
from datetime import datetime

async def run_pipeline(case_id: str, file_path: str, db) -> None:
    try:
        # Stage 1
        pdf_res = await load_pdf(file_path)
        avg_conf = sum(pdf_res.ocr_confidence_scores) / len(pdf_res.ocr_confidence_scores) if pdf_res.ocr_confidence_scores else None
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 1, "ocr_applied": pdf_res.ocr_applied, "ocr_confidence_avg": avg_conf}})
        
        # Stage 2
        chunks = chunk_pages(pdf_res.pages)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 2}})
        
        # Stage 3
        embedder = EmbedderService.get_instance()
        emb_vectors = embedder.embed_texts([c.chunk_text for c in chunks])
        await upsert_chunks(db, case_id, chunks, emb_vectors)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 3}})
        
        # Stage 4
        extractor = GeminiExtractor()
        full_text = " ".join(pdf_res.pages)
        ext_res = await extractor.extract(full_text)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 4}})
        
        # Stage 5
        # (Assuming ext_res processing logic goes here storing into Directives...)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 5, "status": "extraction_complete"}})
    except Exception as e:
        traceback.print_exc()
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"status": "failed", "pipeline_stage": -1}})

# USAGE EXAMPLE:
# background_tasks.add_task(run_pipeline, case_id, filepath, db)
""",
    "app/services/audit_writer.py": """from app.models.user import UserInDB
from app.models.audit import AuditAction
from app.db.collections import AUDIT_LOG
from fastapi import Request
from typing import Optional
from datetime import datetime
from bson import ObjectId

async def write_audit(
    db,
    user: UserInDB,
    action: AuditAction,
    case_id: Optional[str] = None,
    directive_id: Optional[str] = None,
    detail: dict = {},
    request: Optional[Request] = None
) -> None:
    ip_address = request.client.host if request and request.client else None
    doc = {
        "timestamp": datetime.utcnow(),
        "user_id": ObjectId(user.id),
        "user_email": user.email,
        "user_role": user.role,
        "action": action.value,
        "case_id": ObjectId(case_id) if case_id else None,
        "directive_id": ObjectId(directive_id) if directive_id else None,
        "detail": detail,
        "ip_address": ip_address
    }
    await db[AUDIT_LOG].insert_one(doc)
""",
    "app/utils/__init__.py": "",
    "app/utils/ocr_confidence.py": "",
    "app/utils/legal_patterns.py": "",
    "app/utils/pagination.py": "",
    "app/routers/__init__.py": "",
    "app/routers/auth.py": "",
    "app/routers/ingest.py": """from fastapi import APIRouter, Depends, File, UploadFile, BackgroundTasks
from app.core.dependencies import get_current_user, get_db
from app.services.pipeline import run_pipeline
from app.schemas.ingest import IngestResponse
from app.db.collections import CASES
from bson import ObjectId
import uuid
import os

router = APIRouter()

@router.post("/upload", response_model=IngestResponse, status_code=202)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user = Depends(get_current_user),
    db = Depends(get_db)
):
    case_id = str(ObjectId())
    file_path = f"/tmp/{uuid.uuid4()}.pdf"
    with open(file_path, "wb") as f:
        f.write(file.file.read())
    
    # Store initial case in DB (simplified)
    await db[CASES].insert_one({"_id": ObjectId(case_id), "status": "uploaded", "pipeline_stage": 0})
    background_tasks.add_task(run_pipeline, case_id, file_path, db)
    
    return IngestResponse(case_id=case_id, status="processing", message="Upload accepted")
""",
    "app/routers/cases.py": "",
    "app/routers/directives.py": """from fastapi import APIRouter
router = APIRouter()
""",
    "app/routers/audit.py": """from fastapi import APIRouter
router = APIRouter()
""",
    "app/routers/health.py": """from fastapi import APIRouter

router = APIRouter()

@router.get("")
async def health():
    return {"status": "ok", "version": "1.0.0"}

@router.get("/deep")
async def deep_health():
    return {"status": "ok"}
""",
    "app/main.py": """from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.db import mongodb, indexes
from app.services.embedder import EmbedderService
from app.routers import health, ingest

@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    EmbedderService.get_instance()
    await indexes.create_all_indexes(mongodb.get_database())
    yield
    await mongodb.disconnect()

app = FastAPI(
    title="NyaayaSetu API",
    description="Court judgment compliance pipeline",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(ingest.router, prefix="/api/v1/ingest", tags=["ingest"])
""",
    "README.md": "# NyaayaSetu Backend\\n",
    "tests/__init__.py": "",
    "tests/conftest.py": "",
    "tests/test_auth.py": "",
    "tests/test_ingest.py": "",
    "tests/test_pipeline.py": "",
    "tests/test_directives.py": "",
    "tests/test_deadline_calculator.py": "",
    "scripts/seed_users.py": """from app.db.mongodb import connect, get_database, disconnect
from app.core.security import hash_password
from app.db.collections import USERS
import asyncio

async def seed():
    await connect()
    db = get_database()
    DEMO_USERS = [
        {"email": "admin@nyaayasetu.gov.in", "password": "Admin@123", "full_name": "Rajesh Kumar", "role": "admin", "department": None},
        {"email": "legal@nyaayasetu.gov.in", "password": "Legal@123", "full_name": "Priya Sharma", "role": "legal_officer", "department": "Legal Cell"},
        {"email": "dept@nyaayasetu.gov.in", "password": "Dept@123", "full_name": "Arun Verma", "role": "dept_head", "department": "Public Works Department"},
        {"email": "verifier@nyaayasetu.gov.in", "password": "Verify@123", "full_name": "Sunita Patel", "role": "verifier", "department": "CCMS Cell"},
    ]
    for u in DEMO_USERS:
        u["hashed_password"] = hash_password(u.pop("password"))
        await db[USERS].update_one({"email": u["email"]}, {"$set": u}, upsert=True)
    await disconnect()

if __name__ == "__main__":
    asyncio.run(seed())
"""
}

# Create all files and directories
for path, content in files.items():
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Scaffolding complete.")
