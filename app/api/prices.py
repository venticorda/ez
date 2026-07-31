from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.api.schemas import PriceOut
from app.db.models import Price
from app.db.session import get_db

router = APIRouter(prefix="/prices", tags=["prices"])

Ticker = Annotated[str, Query(..., description="Ticker/index name, e.g. btc_usd")]
DbSession = Annotated[Session, Depends(get_db)]


def _to_out(row: Price) -> PriceOut:
    return PriceOut(ticker=row.ticker, price=float(row.price), ts=row.ts)


@router.get("/all", response_model=list[PriceOut])
def get_all_prices(
    ticker: Ticker,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt: Select = (
        select(Price)
        .where(Price.ticker == ticker)
        .order_by(Price.ts.asc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.execute(stmt).scalars().all()
    return [_to_out(r) for r in rows]


@router.get("/last", response_model=PriceOut)
def get_last_price(ticker: Ticker, db: DbSession):
    stmt: Select = select(Price).where(Price.ticker == ticker).order_by(Price.ts.desc()).limit(1)
    row = db.execute(stmt).scalars().first()
    if not row:
        raise HTTPException(status_code=404, detail="No data for ticker")
    return _to_out(row)


@router.get("/by-date", response_model=list[PriceOut])
def get_prices_by_date(
    ticker: Ticker,
    db: DbSession,
    from_ts: int | None = Query(None, description="UNIX timestamp (seconds), inclusive"),
    to_ts: int | None = Query(None, description="UNIX timestamp (seconds), inclusive"),
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = select(Price).where(Price.ticker == ticker)
    if from_ts is not None:
        stmt = stmt.where(Price.ts >= from_ts)
    if to_ts is not None:
        stmt = stmt.where(Price.ts <= to_ts)
    stmt = stmt.order_by(Price.ts.asc()).limit(limit).offset(offset)
    rows = db.execute(stmt).scalars().all()
    return [_to_out(r) for r in rows]
