from pydantic import BaseModel, Field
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
