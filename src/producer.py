"""Отдельный producer для ручного запуска (основной сценарий — src.benchmark)."""

from __future__ import annotations

import argparse
import asyncio
import time

from src.brokers import create_broker
from src.common.message import build_message


async def run(broker_name: str, size: int, rate: int, count: int) -> None:
    broker = create_broker(broker_name)
    await broker.setup()
    interval = 1.0 / rate if rate > 0 else 0.0
    next_send = time.monotonic()
    sent = 0
    try:
        while sent < count:
            await broker.publish(build_message(size))
            sent += 1
            if interval > 0:
                next_send += interval
                sleep_for = next_send - time.monotonic()
                if sleep_for > 0:
                    await asyncio.sleep(sleep_for)
        print(f"Sent {sent} messages")
    finally:
        await broker.close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--broker", required=True, choices=["rabbitmq", "redis"])
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--rate", type=int, default=1000)
    p.add_argument("--count", type=int, default=10000)
    args = p.parse_args()
    asyncio.run(run(args.broker, args.size, args.rate, args.count))


if __name__ == "__main__":
    main()
