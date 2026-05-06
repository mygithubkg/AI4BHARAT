from pydantic import BaseModel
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
