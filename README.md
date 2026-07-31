## Deribit price collector + API

Реализация тестового задания для компании **ООО «Простые Решения»**.

Кратко: клиент Deribit (index price) + сохранение в PostgreSQL + внешнее API на FastAPI.

### Текст тестового задания

> Тестовое задание на позицию junior backend разработчика  
> Задание:  
> 1. Написать клиент для криптобиржи Deribit (https://docs.deribit.com/). Клиент должен каждую минуту забирать с биржи текущую цену btc_usd и eth_usd (index price валюты) после чего сохранять в базу данных тикер валюты, текущую цену и время в UNIX timestamp.  
> 2. Написать внешнее API для обработки сохраненных данных на FastAPI.  
>
> Обязательные требования:  
> 1. API должно включать в себя следующие методы:  
>    - Получение всех сохраненных данных по указанной валюте  
>    - Получение последней цены валюты  
>    - Получение цены валюты с фильтром по дате  
>    Все методы должны быть GET и у каждого метода должен быть обязательный query-параметр “ticker”.  
>
> 2. В качестве БД использовать PostgreSQL.  
> 3. Код выложить на gitlab с подробным readme и документацией по разворачиванию. В readme добавить секцию Design decisions.  
> 4. Для периодического получения цен использовать Celery.  
>
> Необязательные требования:  
> 1. Написать unit тесты для основных методов  
> 2. Развернуть приложение в двух контейнерах для приложения и базы данных.  
> 3. Применить aiohttp при написании клиента.  
>
> Критерии оценки:  
> 1. Чистая архитектура/чистый код  
> 2. Нейминг  
> 3. Отсутсвие глобальных переменных  
> 4. Умение использовать ООП  
> 5. Понимание принятых решений и способность их объяснить  

### Требования к окружению

- Docker + Docker Compose (рекомендуется)
- Или локально: Python 3.11+, PostgreSQL, Redis

### Быстрый старт (Docker)

1. Убедитесь, что Docker Engine запущен.

2. Запуск инфраструктуры и приложения (web + worker + beat + db + redis):

```bash
docker compose up --build
```

3. Применение миграций (создание таблицы `prices` в Postgres):

```bash
docker compose exec web alembic upgrade head
```

4. Проверка API:

- Swagger: `http://localhost:8000/docs`

### Сервисы в Docker Compose

Поднимаются отдельные контейнеры:

- `web` — FastAPI (`uvicorn app.main:app`)
- `worker` — Celery worker (обработка задач)
- `beat` — Celery beat (планировщик задачи сбора цен раз в минуту)
- `db` — PostgreSQL
- `redis` — брокер сообщений для Celery

### Локальный запуск (без Docker)

Переменные окружения:

- `DATABASE_URL` (например `postgresql+psycopg2://user:pass@localhost:5432/deribit`)
- `CELERY_BROKER_URL` (например `redis://localhost:6379/0`)
- `CELERY_RESULT_BACKEND` (например `redis://localhost:6379/1`)
- `DERIBIT_TICKERS` (опционально, список индексов через запятую; по умолчанию `btc_usd,eth_usd`)

Команды (в разных терминалах):

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
celery -A app.celery_app:celery_app worker -l info
celery -A app.celery_app:celery_app beat -l info --pidfile=
```

### Запуск тестов

- **Через Docker** (рекомендуемый способ):

```bash
docker compose up -d --build
docker compose exec web pytest
```

- **Локально** (без Docker), из корня проекта:

```bash
pip install -r requirements.txt
pytest
```

Если локально Python не видит пакет `app`, можно явно указать `PYTHONPATH`:

```bash
PYTHONPATH=. pytest
```

## API

Все методы — **GET**, и у каждого обязателен query-параметр `ticker`.

- `GET /prices/all?ticker=btc_usd` — все записи по тикеру (пагинация: `limit`, `offset`).
- `GET /prices/last?ticker=btc_usd` — последняя запись по тикеру.
- `GET /prices/by-date?ticker=btc_usd&from_ts=1700000000&to_ts=1700003600` — записи по тикеру в диапазоне `ts` (пагинация: `limit`, `offset`).

Параметры пагинации:

- `limit` — количество записей (по умолчанию 100, максимум 1000).
- `offset` — сколько записей пропустить (по умолчанию 0).

Примеры вызовов:

```bash
# все записи по BTC
curl "http://localhost:8000/prices/all?ticker=btc_usd"

# последняя цена BTC
curl "http://localhost:8000/prices/last?ticker=btc_usd"

# цены BTC за интервал по UNIX-времени (секунды)
curl "http://localhost:8000/prices/by-date?ticker=btc_usd&from_ts=1773437000&to_ts=1773438000"

# пагинация: 50 записей, начиная со 100-й
curl "http://localhost:8000/prices/all?ticker=btc_usd&limit=50&offset=100"
```

### Структура проекта

- `app/main.py` — инициализация FastAPI-приложения и подключение роутеров.
- `app/api/` — HTTP-слой:
  - `prices.py` — эндпойнты `/prices/*`.
  - `schemas.py` — pydantic-схемы ответов.
- `app/db/` — работа с БД:
  - `models.py` — ORM-модель `Price`.
  - `session.py` — создание `engine`, фабрики сессий и dependency `get_db`.
- `app/deribit/` — HTTP-клиент к Deribit (`public/get_index_price`).
- `app/tasks/` — Celery-задачи, в т.ч. периодический сбор цен.
- `app/celery_app.py` — конфигурация Celery (broker, backend, beat schedule).
- `alembic/` — миграции схемы БД.
- `tests/` — unit-тесты для API.

### Как это работает

- Celery Beat каждые 60 секунд запускает задачу `collect_index_prices`.
- Задача через `DeribitClient` опрашивает Deribit по индексам из `DERIBIT_TICKERS` (по умолчанию `btc_usd` и `eth_usd`) и получает текущее `index_price`. Запросы по всем тикерам выполняются параллельно (`asyncio.gather`).
- Для каждой валюты создаётся запись в таблице `prices` с полями:
  - `ticker` (например, `btc_usd`),
  - `price` (значение index price),
  - `ts` (UNIX timestamp в секундах на момент запроса).
- FastAPI-эндпойнты читают эти данные из Postgres:
  - `/prices/all` — все записи по тикеру в хронологическом порядке (с пагинацией).
  - `/prices/last` — последняя запись по тикеру.
  - `/prices/by-date` — выборка по тикеру и диапазону `ts` (с пагинацией).

### Alembic (миграции БД)

- В папке `alembic/versions` лежит миграция `0001_create_prices_table.py`, которая создаёт таблицу `prices` и индексы.
- При изменении моделей (например, добавлении нового поля) можно:
  - изменить `app/db/models.py`,
  - сгенерировать миграцию `alembic revision --autogenerate -m "..."`,
  - применить её командой `alembic upgrade head`.
- В Docker это выполняется через:

```bash
docker compose exec web alembic upgrade head
```

### Design decisions

- **PostgreSQL + SQLAlchemy 2.0 (sync)**: простая и читаемая реализация; одинаковый подход для FastAPI и Celery. Для объёма данных этого задания async-сессия не даёт выигрыша — при росте нагрузки перешли бы на `asyncpg`.
- **Celery + Beat**: периодическая задача раз в минуту без отдельного cron/daemon; ретраи с backoff и мониторинг из коробки.
- **Redis как broker**: самый простой брокер для локального/тестового запуска.
- **aiohttp клиент Deribit**: асинхронные запросы к внешнему API с переиспользованием `ClientSession` (connection pooling); внутри Celery задачи используется `asyncio.run(...)`.
- **Обработка ошибок Deribit**: отдельный `DeribitAPIError`; проверяется JSON-RPC `error`-пейлоад (Deribit может вернуть ошибку с HTTP 200), а не только HTTP-статус.
- **Пагинация**: `limit`/`offset` на эндпойнтах со списками — данные копятся каждую минуту, без ограничения выборки ответ растёт неограниченно.
- **Хранение времени**: UNIX timestamp (seconds) как `BIGINT` — напрямую соответствует требованию ТЗ и не зависит от таймзоны приложения.
- **Индексы**: составной индекс `(ticker, ts)` покрывает все три запроса; отдельные индексы по `ticker` и `ts` оставлены как избыточные «на всякий случай» — при большой нагрузке их можно убрать.
- **Тесты**: in-memory SQLite с общим соединением (`StaticPool`) — тесты не оставляют артефактов на диске и не зависят от текущего времени.

