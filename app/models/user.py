from pydantic import BaseModel, EmailStr, Field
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
