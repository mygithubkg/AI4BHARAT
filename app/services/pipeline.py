import traceback
from bson import ObjectId
from app.db.collections import CASES, DIRECTIVES
from app.services.pdf_loader import load_pdf
from app.services.chunker import chunk_pages
from app.services.embedder import EmbedderService
from app.services.vector_store import upsert_chunks
from app.services.gemini_extractor import GeminiExtractor
from app.services.deadline_calculator import calculate_appeal_windows, calculate_directive_deadline
from datetime import datetime

async def run_pipeline(case_id: str, file_path: str, db) -> None:
    try:
        # Stage 1
        pdf_res = await load_pdf(file_path)
        avg_conf = sum(pdf_res.ocr_confidence_scores) / len(pdf_res.ocr_confidence_scores) if pdf_res.ocr_confidence_scores else None
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 1, "ocr_applied": pdf_res.ocr_applied, "ocr_confidence_avg": avg_conf}})
        
        # Stage 2
        chunks = chunk_pages(pdf_res.pages)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 2}})
        
        # Stage 3
        embedder = EmbedderService.get_instance()
        emb_vectors = embedder.embed_texts([c.chunk_text for c in chunks])
        await upsert_chunks(db, case_id, chunks, emb_vectors)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 3}})
        
        # Stage 4
        extractor = GeminiExtractor()
        full_text = " ".join(pdf_res.pages)
        ext_res = await extractor.extract(full_text)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 4}})
        
        # Stage 5
        # (Assuming ext_res processing logic goes here storing into Directives...)
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"pipeline_stage": 5, "status": "extraction_complete"}})
    except Exception as e:
        traceback.print_exc()
        await db[CASES].update_one({"_id": ObjectId(case_id)}, {"$set": {"status": "failed", "pipeline_stage": -1}})

# USAGE EXAMPLE:
# background_tasks.add_task(run_pipeline, case_id, filepath, db)
