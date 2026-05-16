from __future__ import annotations

from typing import AsyncIterator

import aio_pika
from aio_pika import DeliveryMode, Message

from src.brokers.base import BrokerClient
from src.common.config import QUEUE_NAME, RABBITMQ_URL


class RabbitMQBroker(BrokerClient):
    def __init__(self) -> None:
        self._connection: aio_pika.RobustConnection | None = None
        self._channel: aio_pika.Channel | None = None
        self._queue: aio_pika.Queue | None = None

    async def setup(self) -> None:
        self._connection = await aio_pika.connect_robust(RABBITMQ_URL)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=100)
        self._queue = await self._channel.declare_queue(
            QUEUE_NAME,
            durable=True,
            auto_delete=False,
        )

    async def reset(self) -> None:
        if self._queue is None:
            await self.setup()
        assert self._queue is not None
        await self._queue.purge()

    async def publish(self, body: bytes) -> None:
        assert self._channel is not None
        await self._channel.default_exchange.publish(
            Message(body, delivery_mode=DeliveryMode.PERSISTENT),
            routing_key=QUEUE_NAME,
        )

    async def consume(self) -> AsyncIterator[bytes]:
        assert self._queue is not None
        async with self._queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    yield message.body

    async def backlog(self) -> int:
        assert self._queue is not None
        declaration = await self._queue.declare()
        return declaration.message_count

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
