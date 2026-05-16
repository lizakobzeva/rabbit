from __future__ import annotations

from typing import AsyncIterator

from redis.asyncio import Redis

from src.brokers.base import BrokerClient
from src.common.config import (
    CONSUMER_GROUP,
    CONSUMER_NAME,
    REDIS_URL,
    STREAM_KEY,
)


class RedisStreamsBroker(BrokerClient):
    def __init__(self) -> None:
        self._redis: Redis | None = None

    async def setup(self) -> None:
        self._redis = Redis.from_url(REDIS_URL, decode_responses=False)
        try:
            await self._redis.xgroup_create(
                STREAM_KEY,
                CONSUMER_GROUP,
                id="0",
                mkstream=True,
            )
        except Exception as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def reset(self) -> None:
        assert self._redis is not None
        await self._redis.delete(STREAM_KEY)
        try:
            await self._redis.xgroup_destroy(STREAM_KEY, CONSUMER_GROUP)
        except Exception:
            pass
        await self.setup()

    async def publish(self, body: bytes) -> None:
        assert self._redis is not None
        await self._redis.xadd(STREAM_KEY, {"body": body})

    async def consume(self) -> AsyncIterator[bytes]:
        assert self._redis is not None
        while True:
            entries = await self._redis.xreadgroup(
                CONSUMER_GROUP,
                CONSUMER_NAME,
                {STREAM_KEY: ">"},
                count=100,
                block=1000,
            )
            if not entries:
                continue
            for _stream, messages in entries:
                for message_id, fields in messages:
                    body = fields[b"body"]
                    await self._redis.xack(STREAM_KEY, CONSUMER_GROUP, message_id)
                    yield body

    async def backlog(self) -> int:
        assert self._redis is not None
        length = int(await self._redis.xlen(STREAM_KEY))
        try:
            pending = await self._redis.xpending(STREAM_KEY, CONSUMER_GROUP)
            if isinstance(pending, dict):
                pending_count = int(pending.get("pending", 0))
            else:
                pending_count = int(pending[0])
        except Exception:
            pending_count = 0
        return length + pending_count

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
