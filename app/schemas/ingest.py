from pydantic import BaseModel

class IngestResponse(BaseModel):
    case_id: str
    status: str
    message: str
