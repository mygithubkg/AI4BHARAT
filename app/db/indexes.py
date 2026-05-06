from pymongo import IndexModel, ASCENDING, DESCENDING
from app.db import collections

async def create_all_indexes(db) -> None:
    # Users
    await db[collections.USERS].create_index("email", unique=True)

    # Cases
    await db[collections.CASES].create_index([("status", ASCENDING), ("created_at", ASCENDING)])

    # Directives
    await db[collections.DIRECTIVES].create_index([
        ("case_id", ASCENDING), 
        ("verification_status", ASCENDING), 
        ("confidence_level", ASCENDING)
    ])

    # Audit Log
    await db[collections.AUDIT_LOG].create_index([
        ("case_id", ASCENDING), 
        ("timestamp", DESCENDING)
    ])

    # Chunks
    await db[collections.CHUNKS].create_index("case_id")

    # Atlas Vector Search Instruction:
    # -------------------------------------------------------------
    # NOTE: Atlas Vector Search indexes cannot be created via pymongo 
    # create_index. Instead, use the Atlas Data API or instruct the 
    # developer to create the index manually in Atlas UI with this definition:
    # {
    #   "fields": [{
    #     "type": "vector",
    #     "path": "embedding",
    #     "numDimensions": 384,
    #     "similarity": "cosine"
    #   }]
    # }
    # -------------------------------------------------------------
