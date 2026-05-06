from pydantic import BaseModel, Field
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
