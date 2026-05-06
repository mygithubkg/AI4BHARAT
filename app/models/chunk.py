from pydantic import BaseModel, Field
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
