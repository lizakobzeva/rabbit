from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    rank = (len(sorted_vals) - 1) * (p / 100.0)
    low = int(rank)
    high = min(low + 1, len(sorted_vals) - 1)
    weight = rank - low
    return sorted_vals[low] * (1 - weight) + sorted_vals[high] * weight


@dataclass
class RunMetrics:
    broker: str
    message_size_bytes: int
    target_rate: int
    duration_sec: int
    sent: int = 0
    received: int = 0
    errors: int = 0
    publish_errors: int = 0
    consume_errors: int = 0
    latencies_ms: list[float] = field(default_factory=list)
    elapsed_sec: float = 0.0
    cpu_percent_avg: float | None = None
    memory_mb_avg: float | None = None
    queue_backlog_end: int | None = None

    @property
    def lost(self) -> int:
        return max(0, self.sent - self.received)

    @property
    def throughput_sent(self) -> float:
        if self.elapsed_sec <= 0:
            return 0.0
        return self.sent / self.elapsed_sec

    @property
    def throughput_received(self) -> float:
        if self.elapsed_sec <= 0:
            return 0.0
        return self.received / self.elapsed_sec

    def latency_summary(self) -> dict[str, float | None]:
        if not self.latencies_ms:
            return {"avg_ms": None, "p95_ms": None, "max_ms": None}
        vals = self.latencies_ms
        return {
            "avg_ms": sum(vals) / len(vals),
            "p95_ms": _percentile(vals, 95),
            "max_ms": max(vals),
        }

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("latencies_ms", None)
        data.update(self.latency_summary())
        data["lost"] = self.lost
        data["throughput_sent"] = round(self.throughput_sent, 2)
        data["throughput_received"] = round(self.throughput_received, 2)
        return data

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
