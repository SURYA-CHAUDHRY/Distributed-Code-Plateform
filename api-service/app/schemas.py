from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SubmissionStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"


class CreateSubmissionRequest(BaseModel):
    language: str = Field(..., examples=["python"])
    code: str = Field(..., min_length=1)


class CreateSubmissionResponse(BaseModel):
    submissionId: str
    status: SubmissionStatus


class SubmissionResponse(BaseModel):
    submissionId: str
    language: str
    code: str
    status: SubmissionStatus
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    exitCode: Optional[int] = None
    error: Optional[str] = None
    createdAt: datetime
    updatedAt: datetime


class SubmissionListItem(BaseModel):
    submissionId: str
    language: str
    status: SubmissionStatus
    createdAt: datetime
    updatedAt: datetime


class QueueJobMessage(BaseModel):
    submissionId: str
    language: str
    code: str


class RedisStatusEvent(BaseModel):
    submissionId: str
    status: SubmissionStatus
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    exitCode: Optional[int] = None
    error: Optional[str] = None
