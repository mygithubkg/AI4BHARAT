from typing import List
from app.services.chunker import ChunkResult
from app.db.collections import CHUNKS
from bson import ObjectId
from datetime import datetime

async def upsert_chunks(db, case_id: str, chunks: List[ChunkResult], embeddings: List[List[float]]) -> None:
    docs = []
    for chunk, emb in zip(chunks, embeddings):
        docs.append({
            "case_id": ObjectId(case_id),
            "chunk_text": chunk.chunk_text,
            "embedding": emb,
            "page_number": chunk.page_number,
            "paragraph_index": chunk.paragraph_index,
            "created_at": datetime.utcnow()
        })
    if docs:
        await db[CHUNKS].insert_many(docs)

async def similarity_search(db, query_embedding: List[float], case_id: str, top_k: int = 5) -> List[dict]:
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 100,
                "limit": top_k,
                "filter": {"case_id": ObjectId(case_id)}
            }
        },
        {
            "$project": {
                "chunk_text": 1,
                "page_number": 1,
                "paragraph_index": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]
    return await db[CHUNKS].aggregate(pipeline).to_list(length=top_k)

# USAGE EXAMPLE:
# await upsert_chunks(db, case_id, chunks, embeddings)
