from __future__ import annotations

import os
from dataclasses import dataclass

QUEUE_NAME = "benchmark_queue"
STREAM_KEY = "benchmark:stream"
CONSUMER_GROUP = "benchmark_group"
CONSUMER_NAME = "benchmark_consumer_1"

MESSAGE_SIZES_BYTES = [128, 1024, 10 * 1024, 100 * 1024]
TARGET_RATES = [1000, 5000, 10000]
DEFAULT_DURATION_SEC = 30
DRAIN_TIMEOUT_SEC = 15

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


@dataclass(frozen=True)
class RunConfig:
    broker: str
    message_size_bytes: int
    target_rate: int
    duration_sec: int = DEFAULT_DURATION_SEC
