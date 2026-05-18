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
    async def update_status(
        cls,
        submission_id: str,
        status: SubmissionStatus,
        stdout: Optional[str] = None,
        stderr: Optional[str] = None,
        exit_code: Optional[int] = None,
        error: Optional[str] = None,
    ) -> None:
        update: dict[str, Any] = {
            "status": status.value,
            "updatedAt": utc_now(),
        }
        if stdout is not None:
            update["stdout"] = stdout
        if stderr is not None:
            update["stderr"] = stderr
        if exit_code is not None:
            update["exitCode"] = exit_code
        if error is not None:
            update["error"] = error

        await cls.submissions().update_one(
            {"_id": ObjectId(submission_id)},
            {"$set": update},
        )
