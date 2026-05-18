from datetime import datetime, timezone
from typing import Any, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings
from app.schemas import SubmissionStatus


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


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
    def submissions(cls):
        assert cls.db is not None
        return cls.db.submissions

    @classmethod
    def doc_to_response(cls, doc: dict[str, Any]) -> dict[str, Any]:
        return {
            "submissionId": str(doc["_id"]),
            "language": doc["language"],
            "code": doc["code"],
            "status": doc["status"],
            "stdout": doc.get("stdout"),
            "stderr": doc.get("stderr"),
            "exitCode": doc.get("exitCode"),
            "error": doc.get("error"),
            "createdAt": doc["createdAt"],
            "updatedAt": doc["updatedAt"],
        }

    @classmethod
    async def create_submission(cls, language: str, code: str) -> dict[str, Any]:
        now = utc_now()
        doc = {
            "language": language,
            "code": code,
            "status": SubmissionStatus.QUEUED.value,
            "stdout": None,
            "stderr": None,
            "exitCode": None,
            "error": None,
            "createdAt": now,
            "updatedAt": now,
        }
        result = await cls.submissions().insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    @classmethod
    async def get_submission(cls, submission_id: str) -> Optional[dict[str, Any]]:
        if not ObjectId.is_valid(submission_id):
            return None
        return await cls.submissions().find_one({"_id": ObjectId(submission_id)})

    @classmethod
    async def list_submissions(cls, limit: int = 50) -> list[dict[str, Any]]:
        cursor = cls.submissions().find().sort("createdAt", -1).limit(limit)
        return await cursor.to_list(length=limit)
