import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "ontrack_hometown")

client: AsyncIOMotorClient | None = None
_db = None


async def connect_to_mongo():
    global client, _db

    if not MONGODB_URI:
        raise RuntimeError("MONGODB_URI is missing in .env")

    client = AsyncIOMotorClient(MONGODB_URI)
    _db = client[MONGODB_DB_NAME]

    await client.admin.command("ping")
    print("MongoDB connected successfully")


async def close_mongo_connection():
    global client

    if client:
        client.close()
        print("MongoDB connection closed")


def get_mongo_db():
    if _db is None:
        raise RuntimeError("MongoDB is not connected")

    return _db
