from app.db.mongodb import connect, get_database, disconnect
from app.core.security import hash_password
from app.db.collections import USERS
import asyncio

async def seed():
    await connect()
    db = get_database()
    DEMO_USERS = [
        {"email": "admin@nyaayasetu.gov.in", "password": "Admin@123", "full_name": "Rajesh Kumar", "role": "admin", "department": None},
        {"email": "legal@nyaayasetu.gov.in", "password": "Legal@123", "full_name": "Priya Sharma", "role": "legal_officer", "department": "Legal Cell"},
        {"email": "dept@nyaayasetu.gov.in", "password": "Dept@123", "full_name": "Arun Verma", "role": "dept_head", "department": "Public Works Department"},
        {"email": "verifier@nyaayasetu.gov.in", "password": "Verify@123", "full_name": "Sunita Patel", "role": "verifier", "department": "CCMS Cell"},
    ]
    for u in DEMO_USERS:
        u["hashed_password"] = hash_password(u.pop("password"))
        await db[USERS].update_one({"email": u["email"]}, {"$set": u}, upsert=True)
    await disconnect()

if __name__ == "__main__":
    asyncio.run(seed())
