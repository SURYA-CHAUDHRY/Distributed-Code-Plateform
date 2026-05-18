import asyncio
import json
import logging
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Database
from app.schemas import RedisStatusEvent, SubmissionStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TERMINAL_STATUSES = {
    SubmissionStatus.COMPLETED,
    SubmissionStatus.FAILED,
    SubmissionStatus.TIMEOUT,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await Database.connect()
    logger.info("WebSocket service started")
    yield
    await Database.disconnect()


app = FastAPI(title="Code Platform WebSocket", lifespan=lifespan)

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


def channel_for(submission_id: str) -> str:
    return f"{settings.redis_channel_prefix}{submission_id}"


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    submissionId: str = Query(..., alias="submissionId"),
):
    await websocket.accept()
    logger.info("WebSocket connected submissionId=%s", submissionId)

    # Send current state from MongoDB (handles reconnect / missed events)
    current = await Database.get_submission(submissionId)
    if current:
        await websocket.send_json(current)
        if current["status"] in {s.value for s in TERMINAL_STATUSES}:
            await websocket.close()
            return
    else:
        await websocket.send_json({"submissionId": submissionId, "status": "QUEUED"})
        await websocket.close(code=4004, reason="Submission not found")
        return

    redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)
    pubsub = redis_client.pubsub()
    channel = channel_for(submissionId)

    try:
        await pubsub.subscribe(channel)

        async def redis_listener():
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    event = RedisStatusEvent(**data)
                    await websocket.send_json(event.model_dump())
                    if event.status in TERMINAL_STATUSES:
                        return

        async def heartbeat():
            while True:
                await asyncio.sleep(30)
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    return

        listener_task = asyncio.create_task(redis_listener())
        heartbeat_task = asyncio.create_task(heartbeat())
        done = False

        try:
            while not done and not listener_task.done():
                try:
                    await websocket.receive_text()
                except WebSocketDisconnect:
                    done = True
                except Exception:
                    done = True
            if listener_task.done():
                await listener_task
        finally:
            listener_task.cancel()
            heartbeat_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass
            try:
                await heartbeat_task
            except asyncio.CancelledError:
                pass

        if listener_task.done() and not listener_task.cancelled():
            await websocket.close()

    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        await redis_client.aclose()
        logger.info("WebSocket disconnected submissionId=%s", submissionId)
