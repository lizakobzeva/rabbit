#!/usr/bin/env python3
"""Запуск полной серии экспериментов из задания."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.common.config import (  # noqa: E402
    DEFAULT_DURATION_SEC,
    MESSAGE_SIZES_BYTES,
    TARGET_RATES,
)


def run_one(
    broker: str,
    size: int,
    rate: int,
    duration: int,
    quick: bool,
) -> dict:
    cmd = [
        sys.executable,
        "-m",
        "src.benchmark",
        "--broker",
        broker,
        "--size",
        str(size),
        "--rate",
        str(rate),
        "--duration",
        str(duration),
    ]
    print(f"\n>>> {' '.join(cmd)}")
    started = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    elapsed = time.time() - started
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        raise RuntimeError(f"Benchmark failed: {broker} size={size} rate={rate}")

    print(proc.stdout.strip())
    out_path = ROOT / "results" / f"{broker}_{size}B_{rate}rps.json"
    data = json.loads(out_path.read_text(encoding="utf-8"))
    data["wall_time_sec"] = round(elapsed, 2)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--brokers",
        nargs="+",
        default=["rabbitmq", "redis"],
        choices=["rabbitmq", "redis"],
    )
    parser.add_argument("--duration", type=int, default=DEFAULT_DURATION_SEC)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Короткая серия: 128B/1KB и 1000/5000 rps, 10 сек",
    )
    parser.add_argument(
        "--scenario",
        choices=["all", "baseline", "size", "rate"],
        default="all",
        help="Какой блок экспериментов запускать",
    )
    args = parser.parse_args()

    sizes = MESSAGE_SIZES_BYTES
    rates = TARGET_RATES
    duration = args.duration
    if args.quick:
        sizes = [128, 1024]
        rates = [1000, 5000]
        duration = min(10, duration)

    matrix: list[tuple[int, int]] = []

    if args.scenario in ("all", "baseline"):
        matrix.append((1024, 5000))

    if args.scenario in ("all", "size"):
        for size in sizes:
            matrix.append((size, 5000))

    if args.scenario in ("all", "rate"):
        for rate in rates:
            matrix.append((1024, rate))

    if args.scenario == "all":
        seen = set()
        full_matrix: list[tuple[int, int]] = []
        for item in matrix:
            if item not in seen:
                seen.add(item)
                full_matrix.append(item)
        matrix = full_matrix

    results: list[dict] = []
    for broker in args.brokers:
        for size, rate in matrix:
            try:
                row = run_one(broker, size, rate, duration, args.quick)
                results.append(row)
            except Exception as exc:
                print(f"FAILED {broker} {size}B {rate}rps: {exc}")
                results.append(
                    {
                        "broker": broker,
                        "message_size_bytes": size,
                        "target_rate": rate,
                        "errors": -1,
                        "note": str(exc),
                    }
                )
            time.sleep(2)

    summary_path = ROOT / "results" / "summary.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} runs to {summary_path}")


if __name__ == "__main__":
    main()
