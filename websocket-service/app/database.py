from typing import Any, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings


class Database:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None

    @classmethod
    async def connect(cls) -> None:
        cls.client = AsyncIOMotorClient(settings.mongodb_uri)
        cls.db = cls.client.get_default_database()

    @classmethod
    async def disconnect(cls) -> None:
        if cls.client:
            cls.client.close()

    @classmethod
    async def get_submission(cls, submission_id: str) -> Optional[dict[str, Any]]:
        if not ObjectId.is_valid(submission_id):
            return None
        assert cls.db is not None
        doc = await cls.db.submissions.find_one({"_id": ObjectId(submission_id)})
        if not doc:
            return None
        return {
            "submissionId": str(doc["_id"]),
            "status": doc["status"],
            "stdout": doc.get("stdout"),
            "stderr": doc.get("stderr"),
            "exitCode": doc.get("exitCode"),
            "error": doc.get("error"),
        }
