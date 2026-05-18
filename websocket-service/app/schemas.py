from enum import Enum
from typing import Optional

from pydantic import BaseModel


class SubmissionStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"


class RedisStatusEvent(BaseModel):
    submissionId: str
    status: SubmissionStatus
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    exitCode: Optional[int] = None
    error: Optional[str] = None
