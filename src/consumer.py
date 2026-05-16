"""Отдельный consumer для ручного запуска."""

from __future__ import annotations

import argparse
import asyncio

from src.brokers import create_broker
from src.common.message import latency_ms, parse_message


async def run(broker_name: str) -> None:
    broker = create_broker(broker_name)
    await broker.setup()
    count = 0
    try:
        async for body in broker.consume():
            msg = parse_message(body)
            lat = latency_ms(int(msg["sent_at_ns"]))
            count += 1
            if count % 1000 == 0:
                print(f"received={count} last_latency_ms={lat:.2f}")
    finally:
        await broker.close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--broker", required=True, choices=["rabbitmq", "redis"])
    args = p.parse_args()
    asyncio.run(run(args.broker))


if __name__ == "__main__":
    main()
