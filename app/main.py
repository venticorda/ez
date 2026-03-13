from __future__ import annotations

from fastapi import FastAPI

from app.api.prices import router as prices_router

app = FastAPI(title="Deribit Prices API", version="0.1.0")
app.include_router(prices_router)


@app.get("/health")
def health():
    return {"status": "ok"}

