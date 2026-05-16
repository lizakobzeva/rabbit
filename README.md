# Сравнение RabbitMQ и Redis как брокеров сообщений

Стенд: **producer → broker → consumer** с одинаковыми условиями для обоих брокеров.

## Архитектура

```
producer (src/benchmark.py)  →  RabbitMQ (очередь) / Redis (Streams)
                                      ↓
consumer (тот же процесс)    ←  подсчёт latency, throughput, ошибок
```

- Формат сообщения: JSON `{id, sent_at_ns, payload}` фиксированного размера.
- Один producer, один consumer, длительность теста одинаковая.
- Docker: лимиты **1 CPU / 512 MB** на каждый брокер.

## Быстрый старт

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/run_all.sh          # полная серия (~30+ мин)
```

Короткая проверка (для отладки):

```bash
source .venv/bin/activate
python scripts/run_experiments.py --quick --duration 10
python scripts/generate_report.py
```

Один прогон вручную:

```bash
python -m src.benchmark --broker rabbitmq --size 1024 --rate 5000 --duration 30
python -m src.benchmark --broker redis --size 1024 --rate 5000 --duration 30
```

## Эксперименты (как в задании)

| Сценарий | Параметры |
|----------|-----------|
| Базовое сравнение | 1 KB, 5000 msg/s, 30 с |
| Размер сообщения | 128 B, 1 KB, 10 KB, 100 KB при 5000 msg/s |
| Интенсивность | 1000 / 5000 / 10000 msg/s при 1 KB |

Скрипт `scripts/run_experiments.py` пишет JSON в `results/` и сводку в `results/summary.json`.

## Метрики

- throughput (отправлено / получено msg/s)
- средняя задержка, p95, max
- потери (`sent - received`)
- ошибки publish/consume
- backlog в конце прогона

## Отчёт

После прогонов: `REPORT.md` (таблица + выводы). Добавьте скриншоты RabbitMQ Management (`http://localhost:15672`) и `docker stats`.
