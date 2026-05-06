from fastapi import APIRouter, Depends, File, UploadFile, BackgroundTasks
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
