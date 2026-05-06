from pydantic import BaseModel, Field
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
