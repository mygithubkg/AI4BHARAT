from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

class DatabaseInfo:
    client: AsyncIOMotorClient = None

db_info = DatabaseInfo()

async def connect() -> None:
    db_info.client = AsyncIOMotorClient(settings.mongodb_url)

async def disconnect() -> None:
    if db_info.client:
        db_info.client.close()

def get_database():
    return db_info.client[settings.mongodb_db_name]
