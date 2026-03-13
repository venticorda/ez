from __future__ import annotations

from pydantic import BaseModel


class PriceOut(BaseModel):
    ticker: str
    price: float
    ts: int

