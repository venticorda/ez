from __future__ import annotations

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://deribit:deribit@localhost:5432/deribit"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # Deribit
    deribit_base_url: str = "https://www.deribit.com/api/v2"
    deribit_tickers: tuple[str, ...] = ("btc_usd", "eth_usd")

    @field_validator("deribit_tickers", mode="before")
    @classmethod
    def _split_tickers(cls, value: object) -> object:
        """Разрешает задать список тикеров строкой через запятую в env."""
        if isinstance(value, str):
            return tuple(ticker.strip() for ticker in value.split(",") if ticker.strip())
        return value


settings = Settings()

