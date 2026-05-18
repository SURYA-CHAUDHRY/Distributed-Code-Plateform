import json
import logging

import aio_pika

from app.config import settings
from app.schemas import QueueJobMessage

logger = logging.getLogger(__name__)


class JobQueue:
    connection: aio_pika.RobustConnection | None = None
    channel: aio_pika.Channel | None = None

    @classmethod
    async def connect(cls) -> None:
        cls.connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        cls.channel = await cls.connection.channel()
        await cls.channel.declare_queue(settings.queue_name, durable=True)

    @classmethod
    async def disconnect(cls) -> None:
        if cls.connection:
            await cls.connection.close()

    @classmethod
    async def publish_job(cls, job: QueueJobMessage) -> None:
        assert cls.channel is not None
        message = aio_pika.Message(
            body=job.model_dump_json().encode(),
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await cls.channel.default_exchange.publish(
            message,
            routing_key=settings.queue_name,
        )
        logger.info("Published job submissionId=%s", job.submissionId)
