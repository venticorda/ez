from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import aiohttp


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
        session: Optional[aiohttp.ClientSession] = None,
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
            return float(payload["result"]["index_price"])

        if session is not None:
            return await _do_request(session)

        async with aiohttp.ClientSession() as tmp_session:
       	    return await _do_request(tmp_session)

