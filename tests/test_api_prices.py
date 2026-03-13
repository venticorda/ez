from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Price
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine("sqlite+pysqlite:///./test_api.db", future=True)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as c:
            yield c, TestingSessionLocal
    finally:
        app.dependency_overrides.clear()


def test_last_price_404_when_empty(client):
    c, _ = client
    r = c.get("/prices/last", params={"ticker": "btc_usd"})
    assert r.status_code == 404


def test_all_and_last_and_by_date(client):
    c, SessionLocal = client

    now = int(time.time())
    rows = [
        Price(ticker="btc_usd", price=100.0, ts=now - 120),
        Price(ticker="btc_usd", price=101.0, ts=now - 60),
        Price(ticker="btc_usd", price=102.0, ts=now),
        Price(ticker="eth_usd", price=200.0, ts=now),
    ]
    db = SessionLocal()
    try:
        db.add_all(rows)
        db.commit()
    finally:
        db.close()

    r_all = c.get("/prices/all", params={"ticker": "btc_usd"})
    assert r_all.status_code == 200
    assert [x["price"] for x in r_all.json()] == [100.0, 101.0, 102.0]

    r_last = c.get("/prices/last", params={"ticker": "btc_usd"})
    assert r_last.status_code == 200
    assert r_last.json()["price"] == 102.0

    r_range = c.get("/prices/by-date", params={"ticker": "btc_usd", "from_ts": now - 60, "to_ts": now})
    assert r_range.status_code == 200
    assert [x["price"] for x in r_range.json()] == [101.0, 102.0]

