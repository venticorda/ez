from __future__ import annotations

import asyncio
from typing import Self

import pytest

from app.deribit.client import DeribitAPIError, DeribitClient


class FakeResponse:
    """Заглушка aiohttp.ClientResponse: async context manager + raise_for_status + json."""

    def __init__(self, payload: dict) -> None:
        self._payload = payload

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    def raise_for_status(self) -> None:
        return None

    async def json(self) -> dict:
        return self._payload


class FakeSession:
    """Заглушка aiohttp.ClientSession: get() возвращает FakeResponse."""

    def __init__(self, response: FakeResponse) -> None:
        self._response = response

    def get(self, *args: object, **kwargs: object) -> FakeResponse:
        return self._response


def _run(client: DeribitClient, ticker: str, session: FakeSession) -> float:
    return asyncio.run(client.get_index_price(ticker, session=session))


def test_get_index_price_ok() -> None:
    session = FakeSession(FakeResponse({"result": {"index_price": 123.45}}))
    price = _run(DeribitClient("https://example.com"), "btc_usd", session)
    assert price == 123.45


def test_get_index_price_error_payload_raises() -> None:
    session = FakeSession(FakeResponse({"error": {"code": 11110, "message": "invalid index_name"}}))
    with pytest.raises(DeribitAPIError) as exc_info:
        _run(DeribitClient("https://example.com"), "bad_ticker", session)

    assert exc_info.value.code == 11110
    assert "invalid index_name" in str(exc_info.value)


def test_get_index_price_missing_result_raises() -> None:
    session = FakeSession(FakeResponse({"result": {}}))
    with pytest.raises(DeribitAPIError) as exc_info:
        _run(DeribitClient("https://example.com"), "btc_usd", session)

    assert exc_info.value.code == -1
