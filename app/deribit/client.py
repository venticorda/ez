from __future__ import annotations

from dataclasses import dataclass

import aiohttp


class DeribitAPIError(Exception):
    """Поднимается, когда Deribit возвращает error-пейлоад или неожиданный ответ."""

    def __init__(self, code: int, message: str, *, raw: object | None = None) -> None:
        self.code = code
        self.message = message
        self.raw = raw
        super().__init__(f"Deribit API error {code}: {message}")


@dataclass(frozen=True, slots=True)
class DeribitIndexPrice:
    ticker: str
    price: float


class DeribitClient:
    def __init__(self, base_url: str):
        self._base_url = base_url.rstrip("/")

    async def get_index_price(
        self,
        index_name: str,
        session: aiohttp.ClientSession | None = None,
    ) -> float:
        """
        Получить index price по имени индекса.

        Если session не передан, внутри создаётся временная сессия.
        Это удобно для одиночных вызовов, но для периодических задач
        (Celery) лучше переиспользовать одну сессию.
        """
        url = f"{self._base_url}/public/get_index_price"

        async def _do_request(s: aiohttp.ClientSession) -> float:
            async with s.get(
                url,
                params={"index_name": index_name},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as r:
                r.raise_for_status()
                payload = await r.json()
            return _parse_index_price(payload)

        if session is not None:
            return await _do_request(session)

        async with aiohttp.ClientSession() as tmp_session:
            return await _do_request(tmp_session)


def _parse_index_price(payload: object) -> float:
    """Извлечь index_price из JSON-RPC ответа Deribit, пробрасывая ошибки API."""
    if not isinstance(payload, dict):
        raise DeribitAPIError(code=-1, message="Unexpected response type", raw=payload)

    error = payload.get("error")
    if error is not None:
        code = error.get("code", -1) if isinstance(error, dict) else -1
        message = error.get("message", "unknown error") if isinstance(error, dict) else str(error)
        raise DeribitAPIError(code=code, message=message, raw=payload)

    result = payload.get("result")
    if not isinstance(result, dict) or "index_price" not in result:
        raise DeribitAPIError(code=-1, message="Unexpected response payload", raw=payload)

    try:
        return float(result["index_price"])
    except (TypeError, ValueError) as exc:
        raise DeribitAPIError(code=-1, message="Invalid index_price value", raw=payload) from exc
