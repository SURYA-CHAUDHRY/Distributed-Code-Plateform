import asyncio
import json
import logging

import aio_pika

from app.config import settings
from app.database import Database
from app.executor import DockerExecutor
from app.redis_pub import RedisPublisher
from app.schemas import QueueJobMessage, SubmissionStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def process_job(job: QueueJobMessage) -> None:
    submission_id = job.submissionId
    logger.info("Processing job submissionId=%s", submission_id)

    await Database.update_status(submission_id, SubmissionStatus.RUNNING)
    await RedisPublisher.publish_status(submission_id, SubmissionStatus.RUNNING)

    executor = DockerExecutor()
    result = await asyncio.to_thread(executor.run, job.language, job.code)

    if result.timed_out:
        status = SubmissionStatus.TIMEOUT
    elif result.error:
        status = SubmissionStatus.FAILED
    elif result.exit_code == 0:
        status = SubmissionStatus.COMPLETED
    else:
        status = SubmissionStatus.FAILED

    await Database.update_status(
        submission_id,
        status,
        stdout=result.stdout or None,
        stderr=result.stderr or None,
        exit_code=result.exit_code,
        error=result.error,
    )
    await RedisPublisher.publish_status(
        submission_id,
        status,
        stdout=result.stdout or None,
        stderr=result.stderr or None,
        exit_code=result.exit_code,
        error=result.error,
    )
    logger.info("Finished job submissionId=%s status=%s", submission_id, status.value)


async def consume() -> None:
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=1)
    queue = await channel.declare_queue(settings.queue_name, durable=True)

    logger.info("Worker listening on queue=%s", settings.queue_name)

    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            async with message.process():
                try:
                    payload = json.loads(message.body.decode())
                    job = QueueJobMessage(**payload)
                    await process_job(job)
                except Exception:
                    logger.exception("Failed to process message")


async def main() -> None:
    await Database.connect()
    await RedisPublisher.connect()
    try:
        await consume()
    finally:
        await RedisPublisher.disconnect()
        await Database.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
