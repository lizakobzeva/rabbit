from __future__ import annotations

import json
import time
import uuid
from typing import Any


def build_message(target_size_bytes: int) -> bytes:
    """Собирает JSON-сообщение заданного размера (включая обёртку)."""
    msg_id = str(uuid.uuid4())
    sent_at_ns = time.time_ns()
    envelope: dict[str, Any] = {
        "id": msg_id,
        "sent_at_ns": sent_at_ns,
        "payload": "",
    }
    base_len = len(json.dumps(envelope, separators=(",", ":")).encode("utf-8"))
    payload_len = max(0, target_size_bytes - base_len)
    envelope["payload"] = "x" * payload_len
    return json.dumps(envelope, separators=(",", ":")).encode("utf-8")


def parse_message(body: bytes) -> dict[str, Any]:
    return json.loads(body.decode("utf-8"))


def latency_ms(sent_at_ns: int, received_at_ns: int | None = None) -> float:
    received = received_at_ns if received_at_ns is not None else time.time_ns()
    return (received - sent_at_ns) / 1_000_000.0
