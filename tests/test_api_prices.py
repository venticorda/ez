from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Price
from app.db.session import get_db
from app.main import app

# Фиксированные ts, чтобы тесты не зависели от текущего времени (никаких флаков).
TS_BASE = 1_700_000_000


@pytest.fixture()
def client():
    """FastAPI TestClient поверх in-memory SQLite c общим соединением (StaticPool)."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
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
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def seeded_db(client):
    """Фикстура, наполняющая БД тестовыми записями и возвращающая TestClient."""
    c, SessionLocal = client
    rows = [
        Price(ticker="btc_usd", price=100.0, ts=TS_BASE - 120),
        Price(ticker="btc_usd", price=101.0, ts=TS_BASE - 60),
        Price(ticker="btc_usd", price=102.0, ts=TS_BASE),
        Price(ticker="eth_usd", price=200.0, ts=TS_BASE),
    ]
    db = SessionLocal()
    try:
        db.add_all(rows)
        db.commit()
    finally:
        db.close()
    return c


def test_last_price_404_when_empty(client):
    c, _ = client
    r = c.get("/prices/last", params={"ticker": "btc_usd"})
    assert r.status_code == 404


def test_all_returns_all_records_for_ticker(seeded_db):
    r = seeded_db.get("/prices/all", params={"ticker": "btc_usd"})
    assert r.status_code == 200
    assert [x["price"] for x in r.json()] == [100.0, 101.0, 102.0]


def test_last_returns_latest(seeded_db):
    r = seeded_db.get("/prices/last", params={"ticker": "btc_usd"})
    assert r.status_code == 200
    assert r.json()["price"] == 102.0


def test_by_date_filters_range(seeded_db):
    r = seeded_db.get(
        "/prices/by-date",
        params={"ticker": "btc_usd", "from_ts": TS_BASE - 60, "to_ts": TS_BASE},
    )
    assert r.status_code == 200
    assert [x["price"] for x in r.json()] == [101.0, 102.0]


def test_all_pagination_limit(seeded_db):
    r = seeded_db.get("/prices/all", params={"ticker": "btc_usd", "limit": 2})
    assert r.status_code == 200
    assert [x["price"] for x in r.json()] == [100.0, 101.0]


def test_all_pagination_offset(seeded_db):
    r = seeded_db.get("/prices/all", params={"ticker": "btc_usd", "offset": 1})
    assert r.status_code == 200
    assert [x["price"] for x in r.json()] == [101.0, 102.0]


def test_ticker_is_required(client):
    c, _ = client
    assert c.get("/prices/all").status_code == 422
    assert c.get("/prices/last").status_code == 422
    assert c.get("/prices/by-date").status_code == 422


def test_invalid_limit_rejected(seeded_db):
    r = seeded_db.get("/prices/all", params={"ticker": "btc_usd", "limit": 0})
    assert r.status_code == 422
