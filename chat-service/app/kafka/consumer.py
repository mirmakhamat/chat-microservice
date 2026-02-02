import json
import asyncio
import logging

from aiokafka import AIOKafkaConsumer
from sqlalchemy import select

from app.database.db import get_async_session
from app.models.chat import ChatUser
from app.config import settings

logger = logging.getLogger(__name__)

consumer_task: asyncio.Task | None = None

async def consume_user_events():
    consumer = AIOKafkaConsumer(
        "user.registered",
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="chat-service-users",
        value_deserializer=lambda v: json.loads(v.decode("utf-8"))
    )
    await consumer.start()
    try:
        async for msg in consumer:
            event = msg.value
            if event.get("event_type") == "user.registered":
                await handle_user_registered(event["data"])
    finally:
        await consumer.stop()


async def handle_user_registered(data: dict):
    async with get_async_session() as session:
        auth_user_id = data["user_id"]
        username = data["username"]

        result = await session.execute(
            select(ChatUser).where(ChatUser.auth_user_id == auth_user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            session.add(ChatUser(auth_user_id=auth_user_id, username=username))
            await session.commit()
            logger.info(f"Added ChatUser {auth_user_id} / {username}")


def start_consumer_background():
    global consumer_task
    loop = asyncio.get_event_loop()
    consumer_task = loop.create_task(consume_user_events())
