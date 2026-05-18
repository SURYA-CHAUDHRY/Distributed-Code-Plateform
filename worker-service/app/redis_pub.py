import json
import logging

import redis.asyncio as redis

from app.config import settings
from app.schemas import RedisStatusEvent, SubmissionStatus

logger = logging.getLogger(__name__)


class RedisPublisher:
    client: redis.Redis | None = None

    @classmethod
    async def connect(cls) -> None:
        cls.client = redis.from_url(settings.redis_url, decode_responses=True)

    @classmethod
    async def disconnect(cls) -> None:
        if cls.client:
            await cls.client.aclose()

    @classmethod
    def channel_for(cls, submission_id: str) -> str:
        return f"{settings.redis_channel_prefix}{submission_id}"

    @classmethod
    async def publish_status(
        cls,
        submission_id: str,
        status: SubmissionStatus,
        stdout: str | None = None,
        stderr: str | None = None,
        exit_code: int | None = None,
        error: str | None = None,
    ) -> None:
        assert cls.client is not None
        event = RedisStatusEvent(
            submissionId=submission_id,
            status=status,
            stdout=stdout,
            stderr=stderr,
            exitCode=exit_code,
            error=error,
        )
        channel = cls.channel_for(submission_id)
        await cls.client.publish(channel, event.model_dump_json())
        logger.info("Published status submissionId=%s status=%s", submission_id, status.value)
