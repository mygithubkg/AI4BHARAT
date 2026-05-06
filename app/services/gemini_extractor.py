import google.generativeai as genai
import asyncio
import time
import json
from app.core.config import settings

EXTRACTION_PROMPT = """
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
"""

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
