# Отчёт: сравнение RabbitMQ и Redis (single instance)

**Дата:** _(заполните после прогона)_  
**Окружение:** Docker Compose, лимиты 1 CPU / 512 MB на брокер, Python 3, длительность теста 30 с (или `--quick` 10 с).

## Методика

- Один producer и один consumer в `src/benchmark.py`.
- Одинаковый JSON-пayload, одинаковые целевые rate и длительность.
- RabbitMQ: durable queue, persistent messages, manual ack.
- Redis: Streams + consumer group (`XADD` / `XREADGROUP` / `XACK`).

## Скриншоты

1. RabbitMQ Management — очередь и rate во время нагрузки: `http://localhost:15672` (guest/guest)
2. `docker stats` во время пика нагрузки
3. _(опционально)_ график из `results/summary.json`

## Результаты

<!-- AUTO_RESULTS -->

_(Таблица заполняется командой `python scripts/generate_report.py` после `run_experiments.py`)_

## Выводы

_(Обновите после реальных прогонов на вашей машине; ниже — шаблон для заполнения.)_

### 1. Пропускная способность

- **Больше msg/s на малых сообщениях (128 B–1 KB):** _rabbitmq / redis_
- **Больше msg/s на 10 KB:** _…_
- **На 100 KB:** _…_

### 2. Влияние размера сообщения

- Лучше с **маленькими** сообщениями: _…_ (меньше overhead на framing/protocol).
- **Быстрее деградирует** на больших payload: _…_ (рост latency, backlog, ошибок).

### 3. Точка деградации single instance

| Брокер   | Первые признаки (backlog / рост p95) | Ошибки / потери | Комментарий |
|----------|--------------------------------------|-----------------|-------------|
| RabbitMQ | _например ~10 000 msg/s при 1 KB_    | _…_             | _…_         |
| Redis    | _например ~5 000 msg/s при 1 KB_     | _…_             | _…_         |

Признаки деградации: рост `queue_backlog_end`, `lost > 0`, p95 latency >> среднего, publish/consume errors.

### 4. Инструмент нагрузки

Для этого сценария выбран **собственный async producer/consumer**, потому что:

- нужен точный контроль **размера сообщения** и **целевого rate**;
- latency считается по `sent_at_ns` внутри payload;
- k6/Locust/JMeter ориентированы на HTTP, а не на AMQP/Redis Streams без обёрток.

Для HTTP-шлюза поверх брокера уместнее **k6**; для чистого брокера — кастомный скрипт или специализированные утилиты (`rabbitmq-perf-test`, `redis-benchmark` только для Redis protocol, не очередей).

## Краткое резюме

| Критерий | Лидер | Комментарий |
|----------|-------|-------------|
| Throughput (малые msg) | _TBD_ | |
| Большие сообщения (100 KB) | _TBD_ | |
| Стабильность под пиковой нагрузкой | _TBD_ | |
| Простота эксплуатации как очереди | RabbitMQ | Redis Streams требует ручной настройки групп/trim |
