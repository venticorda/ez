from __future__ import annotations

from celery import Celery

from app.settings import settings

celery_app = Celery(
    "deribit_app",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.collect_prices"],
)

celery_app.conf.timezone = "UTC"

# Run every minute
celery_app.conf.beat_schedule = {
    "collect-deribit-index-prices-every-minute": {
        "task": "app.tasks.collect_prices.collect_index_prices",
        "schedule": 60.0,
    }
}

