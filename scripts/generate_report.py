#!/usr/bin/env python3
"""Генерирует markdown-таблицу результатов из results/summary.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "results" / "summary.json"
REPORT = ROOT / "REPORT.md"


def fmt(v, digits=2):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def main() -> None:
    if not SUMMARY.exists():
        print(f"No {SUMMARY}. Run scripts/run_experiments.py first.")
        return

    rows = json.loads(SUMMARY.read_text(encoding="utf-8"))
    header = (
        "| Брокер | Размер | Целевой rate | Отправлено | Получено | Потери | "
        "Ошибки | msg/s (recv) | avg ms | p95 ms | backlog |"
    )
    sep = "|" + "|".join(["---"] * 11) + "|"
    lines = [header, sep]

    for r in rows:
        if r.get("errors") == -1:
            lines.append(
                f"| {r['broker']} | {r['message_size_bytes']} B | {r['target_rate']} | "
                f"FAIL | FAIL | — | — | — | — | — | — |"
            )
            continue
        lines.append(
            f"| {r['broker']} | {r['message_size_bytes']} B | {r['target_rate']} | "
            f"{r.get('sent', '—')} | {r.get('received', '—')} | {r.get('lost', '—')} | "
            f"{r.get('errors', '—')} | {fmt(r.get('throughput_received'))} | "
            f"{fmt(r.get('avg_ms'))} | {fmt(r.get('p95_ms'))} | "
            f"{r.get('queue_backlog_end', '—')} |"
        )

    table = "\n".join(lines)
    template = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    marker = "<!-- AUTO_RESULTS -->"
    if marker in template:
        updated = template.split(marker)[0] + marker + "\n\n" + table + "\n"
    else:
        updated = f"# Отчёт: RabbitMQ vs Redis\n\n{marker}\n\n{table}\n"
    REPORT.write_text(updated, encoding="utf-8")
    print(f"Updated {REPORT}")


if __name__ == "__main__":
    main()
