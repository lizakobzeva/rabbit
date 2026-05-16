from __future__ import annotations

import argparse
import asyncio
import time
from pathlib import Path

from src.brokers import create_broker
from src.common.config import DRAIN_TIMEOUT_SEC, RunConfig
from src.common.message import build_message, latency_ms, parse_message
from src.common.metrics import RunMetrics


async def _consume_loop(
    broker_name: str,
    metrics: RunMetrics,
    stop_event: asyncio.Event,
    idle_timeout_sec: float,
) -> None:
    broker = create_broker(broker_name)
    await broker.setup()
    idle_since: float | None = None
    try:
        async for body in broker.consume():
            idle_since = None
            try:
                msg = parse_message(body)
                metrics.latencies_ms.append(
                    latency_ms(int(msg["sent_at_ns"]))
                )
                metrics.received += 1
            except Exception:
                metrics.consume_errors += 1
                metrics.errors += 1
            if stop_event.is_set() and metrics.received >= metrics.sent:
                break
            if stop_event.is_set():
                now = time.monotonic()
                if idle_since is None:
                    idle_since = now
                elif now - idle_since >= idle_timeout_sec:
                    break
    finally:
        metrics.queue_backlog_end = await broker.backlog()
        await broker.close()


async def _produce_loop(
    broker_name: str,
    cfg: RunConfig,
    metrics: RunMetrics,
    stop_event: asyncio.Event,
) -> None:
    broker = create_broker(broker_name)
    await broker.setup()

    interval = 1.0 / cfg.target_rate if cfg.target_rate > 0 else 0.0
    deadline = time.monotonic() + cfg.duration_sec
    next_send = time.monotonic()
    start = time.monotonic()

    try:
        while time.monotonic() < deadline:
            body = build_message(cfg.message_size_bytes)
            try:
                await broker.publish(body)
                metrics.sent += 1
            except Exception:
                metrics.publish_errors += 1
                metrics.errors += 1

            if interval > 0:
                next_send += interval
                sleep_for = next_send - time.monotonic()
                if sleep_for > 0:
                    await asyncio.sleep(sleep_for)
    finally:
        metrics.elapsed_sec = time.monotonic() - start
        await broker.close()
        stop_event.set()


async def run_benchmark(cfg: RunConfig) -> RunMetrics:
    prep = create_broker(cfg.broker)
    await prep.setup()
    await prep.reset()
    await prep.close()

    metrics = RunMetrics(
        broker=cfg.broker,
        message_size_bytes=cfg.message_size_bytes,
        target_rate=cfg.target_rate,
        duration_sec=cfg.duration_sec,
    )
    stop_event = asyncio.Event()

    consumer_task = asyncio.create_task(
        _consume_loop(cfg.broker, metrics, stop_event, DRAIN_TIMEOUT_SEC)
    )
    await asyncio.sleep(0.5)
    await _produce_loop(cfg.broker, cfg, metrics, stop_event)
    await consumer_task
    return metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark RabbitMQ vs Redis")
    parser.add_argument("--broker", required=True, choices=["rabbitmq", "redis"])
    parser.add_argument("--size", type=int, required=True, help="Message size in bytes")
    parser.add_argument("--rate", type=int, required=True, help="Target messages/sec")
    parser.add_argument("--duration", type=int, default=30, help="Test duration in seconds")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="JSON output path (default: results/<broker>_<size>_<rate>.json)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = RunConfig(
        broker=args.broker,
        message_size_bytes=args.size,
        target_rate=args.rate,
        duration_sec=args.duration,
    )
    metrics = asyncio.run(run_benchmark(cfg))
    out = args.output or Path(
        f"results/{cfg.broker}_{cfg.message_size_bytes}B_{cfg.target_rate}rps.json"
    )
    metrics.save(out)
    summary = metrics.to_dict()
    print(
        f"[{cfg.broker}] sent={summary['sent']} received={summary['received']} "
        f"lost={summary['lost']} errors={summary['errors']} "
        f"throughput={summary['throughput_received']} msg/s "
        f"latency_avg={summary.get('avg_ms')}ms p95={summary.get('p95_ms')}ms "
        f"backlog={summary.get('queue_backlog_end')}"
    )


if __name__ == "__main__":
    main()
