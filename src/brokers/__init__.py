from __future__ import annotations

from src.brokers.base import BrokerClient
from src.brokers.rabbitmq import RabbitMQBroker
from src.brokers.redis_streams import RedisStreamsBroker


def create_broker(name: str) -> BrokerClient:
    brokers = {
        "rabbitmq": RabbitMQBroker,
        "redis": RedisStreamsBroker,
    }
    key = name.lower()
    if key not in brokers:
        raise ValueError(f"Unknown broker: {name}. Use: {', '.join(brokers)}")
    return brokers[key]()
