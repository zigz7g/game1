from __future__ import annotations

import json
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

from market_trader.app.data.cache import DataFrameCache
from market_trader.app.data.data_provider import DataProviderError, HistoryRequest, QuoteRequest, QuoteSnapshot
from market_trader.app.data.providers.base_provider import RoutedMarketDataProvider


BASE_URL = "https://api.coingecko.com/api/v3"


class CoinGeckoProvider(RoutedMarketDataProvider):
    provider_key = "coingecko"

    def __init__(
        self,
        cache: DataFrameCache | None = None,
        api_key: str | None = None,
        enabled: bool = False,
    ) -> None:
        self.cache = cache
        self.api_key = api_key
        self.enabled = enabled

    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        if not self.enabled:
            raise DataProviderError(
                "Крипто-источник CoinGecko пока отключен. Используется запасной источник данных."
            )

        cache_key = f"{self.provider_key}_{request.ticker}_{request.period}_{request.interval}"
        if self.cache:
            cached = self.cache.load(cache_key)
            if cached is not None and not cached.empty:
                return cached

        coin_id = self._coin_id(request.ticker)
        days = self._period_to_days(request.period)
        payload = self._fetch_json(f"/coins/{coin_id}/ohlc", {"vs_currency": "usd", "days": days})

        if not payload:
            raise DataProviderError(f"CoinGecko не вернул историю по {request.ticker}.")

        frame = pd.DataFrame(payload, columns=["timestamp", "Open", "High", "Low", "Close"])
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="ms", utc=True).dt.tz_localize(None)
        frame.set_index("timestamp", inplace=True)
        frame["Volume"] = 0.0
        frame.sort_index(inplace=True)

        if self.cache:
            self.cache.save(cache_key, frame)
        return frame

    def get_quote(self, request: QuoteRequest) -> QuoteSnapshot:
        if not self.enabled:
            raise DataProviderError(
                "Крипто-источник CoinGecko пока отключен. Используется запасной источник данных."
            )

        coin_id = self._coin_id(request.ticker)
        payload = self._fetch_json(
            "/simple/price",
            {
                "ids": coin_id,
                "vs_currencies": "usd",
                "include_last_updated_at": "true",
            },
        )
        raw = payload.get(coin_id)
        if not raw or "usd" not in raw:
            raise DataProviderError(f"CoinGecko не вернул текущую цену по {request.ticker}.")

        updated_at = raw.get("last_updated_at")
        as_of = datetime.fromtimestamp(updated_at) if updated_at else datetime.utcnow()
        return QuoteSnapshot(
            ticker=request.ticker,
            price=float(raw["usd"]),
            provider_key=self.provider_key,
            as_of=as_of,
            currency="USD",
            market_state="live",
        )

    def _fetch_json(self, path: str, query: dict[str, object]) -> dict | list:
        url = f"{BASE_URL}{path}?{urlencode(query)}"
        headers = {"accept": "application/json"}
        if self.api_key:
            headers["x-cg-demo-api-key"] = self.api_key
        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            raise DataProviderError(
                "Не удалось получить данные CoinGecko. Проверьте интернет или повторите позже."
            ) from error

    @staticmethod
    def _coin_id(ticker: str) -> str:
        mapping = {
            "BTC-USD": "bitcoin",
            "ETH-USD": "ethereum",
            "SOL-USD": "solana",
            "BNB-USD": "binancecoin",
            "XRP-USD": "ripple",
        }
        return mapping.get(ticker.upper(), ticker.split("-")[0].lower())

    @staticmethod
    def _period_to_days(period: str) -> str:
        mapping = {
            "1mo": "30",
            "3mo": "90",
            "6mo": "180",
            "1y": "365",
            "2y": "max",
        }
        return mapping.get(period, "365")
