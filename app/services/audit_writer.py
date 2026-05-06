from app.models.user import UserInDB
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
