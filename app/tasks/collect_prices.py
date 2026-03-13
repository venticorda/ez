from __future__ import annotations

import asyncio
import time
from typing import List, Tuple

import aiohttp
from celery.utils.log import get_task_logger
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.db.models import Price
from app.db.session import SessionLocal
from app.deribit.client import DeribitClient
from app.settings import settings

logger = get_task_logger(__name__)


async def _fetch_prices() -> List[Tuple[str, float]]:
    client = DeribitClient(settings.deribit_base_url)
    async with aiohttp.ClientSession() as session:
        btc = await client.get_index_price("btc_usd", session=session)
        eth = await client.get_index_price("eth_usd", session=session)
    return [("btc_usd", btc), ("eth_usd", eth)]


def _save_prices(db: Session, ts: int, rows: List[Tuple[str, float]]) -> None:
    for ticker, price in rows:
        db.add(Price(ticker=ticker, price=price, ts=ts))
    db.commit()


@celery_app.task(
    name="app.tasks.collect_prices.collect_index_prices",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def collect_index_prices() -> int:
    ts = int(time.time())

    try:
        rows = asyncio.run(_fetch_prices())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to fetch prices from Deribit, will retry: %s", exc)
        raise exc

    db = SessionLocal()
    try:
        _save_prices(db, ts, rows)
    finally:
        db.close()
    return ts

