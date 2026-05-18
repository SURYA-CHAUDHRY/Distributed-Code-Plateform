import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.languages import SUPPORTED_LANGUAGES
from app.database import Database
from app.queue import JobQueue
from app.schemas import (
    CreateSubmissionRequest,
    CreateSubmissionResponse,
    QueueJobMessage,
    SubmissionListItem,
    SubmissionResponse,
    SubmissionStatus,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await Database.connect()
    await JobQueue.connect()
    logger.info("API service started")
    yield
    await JobQueue.disconnect()
    await Database.disconnect()


app = FastAPI(title="Code Platform API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/submissions", response_model=CreateSubmissionResponse)
async def create_submission(body: CreateSubmissionRequest):
    if body.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Choose from: {', '.join(sorted(SUPPORTED_LANGUAGES))}",
        )

    code_bytes = len(body.code.encode("utf-8"))
    if code_bytes > settings.max_code_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Code exceeds maximum size of {settings.max_code_bytes} bytes",
        )

    doc = await Database.create_submission(body.language, body.code)
    submission_id = str(doc["_id"])

    await JobQueue.publish_job(
        QueueJobMessage(
            submissionId=submission_id,
            language=body.language,
            code=body.code,
        )
    )

    logger.info("Created submission submissionId=%s", submission_id)
    return CreateSubmissionResponse(
        submissionId=submission_id,
        status=SubmissionStatus.QUEUED,
    )


@app.get("/submissions/{submission_id}", response_model=SubmissionResponse)
async def get_submission(submission_id: str):
    doc = await Database.get_submission(submission_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Submission not found")
    return SubmissionResponse(**Database.doc_to_response(doc))


@app.get("/submissions", response_model=list[SubmissionListItem])
async def list_submissions():
    docs = await Database.list_submissions(limit=50)
    return [
        SubmissionListItem(
            submissionId=str(d["_id"]),
            language=d["language"],
            status=d["status"],
            createdAt=d["createdAt"],
            updatedAt=d["updatedAt"],
        )
        for d in docs
    ]
