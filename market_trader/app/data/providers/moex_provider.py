from __future__ import annotations

import json
from contextlib import suppress
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd

from market_trader.app.data.cache import DataFrameCache
from market_trader.app.data.data_provider import DataProviderError, HistoryRequest
from market_trader.app.data.providers.base_provider import RoutedMarketDataProvider


ISS_BASE_URL = "https://iss.moex.com/iss"


@dataclass(frozen=True)
class MoexRoute:
    engine: str
    market: str
    board: str
    secid: str


class MoexProvider(RoutedMarketDataProvider):
    provider_key = "moex"

    def __init__(self, cache: DataFrameCache | None = None, enabled: bool = False) -> None:
        self.cache = cache
        self.enabled = enabled

    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        if not self.enabled:
            raise DataProviderError(
                "Источник MOEX пока не включен в настройках. Используется запасной источник данных."
            )

        route = self._resolve_route(request.ticker)
        cache_key = f"{self.provider_key}_{route.board}_{route.secid}_{request.period}_{request.interval}"
        if self.cache:
            cached = self.cache.load(cache_key)
            if cached is not None and not cached.empty:
                return cached

        interval = self._map_interval(request.interval)
        date_from, date_till = self._period_to_dates(request.period)
        rows = self._fetch_candles(route, interval=interval, date_from=date_from, date_till=date_till)
        frame = self._normalize_rows(rows)
        if frame.empty:
            raise DataProviderError(
                f"MOEX не вернул историю по активу {request.ticker}. Проверьте тикер или попробуйте позже."
            )

        if self.cache:
            self.cache.save(cache_key, frame)
        return frame

    def _resolve_route(self, ticker: str) -> MoexRoute:
        normalized = ticker.upper()
        secid = normalized.split(".")[0]
        return MoexRoute(engine="stock", market="shares", board="TQBR", secid=secid)

    def _fetch_candles(
        self,
        route: MoexRoute,
        interval: int,
        date_from: date,
        date_till: date,
    ) -> list[dict[str, object]]:
        start = 0
        all_rows: list[dict[str, object]] = []
        while True:
            query = urlencode(
                {
                    "from": date_from.isoformat(),
                    "till": date_till.isoformat(),
                    "interval": interval,
                    "start": start,
                    "iss.meta": "off",
                }
            )
            url = (
                f"{ISS_BASE_URL}/engines/{route.engine}/markets/{route.market}/boards/{route.board}/"
                f"securities/{route.secid}/candles.json?{query}"
            )
            try:
                with urlopen(url, timeout=15) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            except Exception as error:
                raise DataProviderError(
                    "Не удалось получить данные MOEX. Проверьте интернет или повторите позже."
                ) from error

            candles = payload.get("candles", {})
            columns = candles.get("columns", [])
            rows = candles.get("data", [])
            if not rows:
                break

            for row in rows:
                all_rows.append(dict(zip(columns, row)))

            cursor_data = payload.get("candles.cursor", {}).get("data", [])
            if not cursor_data:
                break
            start += len(rows)
            total = int(cursor_data[0][1]) if len(cursor_data[0]) > 1 else start
            if start >= total:
                break

        return all_rows

    def _normalize_rows(self, rows: list[dict[str, object]]) -> pd.DataFrame:
        if not rows:
            return pd.DataFrame()

        frame = pd.DataFrame(rows)
        if frame.empty:
            return frame

        if "begin" not in frame.columns:
            raise DataProviderError("MOEX вернул неполный набор полей по свечам.")

        frame["begin"] = pd.to_datetime(frame["begin"])
        frame.sort_values("begin", inplace=True)
        frame.set_index("begin", inplace=True)

        normalized = pd.DataFrame(index=frame.index)
        normalized["Open"] = pd.to_numeric(frame.get("open"), errors="coerce")
        normalized["High"] = pd.to_numeric(frame.get("high"), errors="coerce")
        normalized["Low"] = pd.to_numeric(frame.get("low"), errors="coerce")
        normalized["Close"] = pd.to_numeric(frame.get("close"), errors="coerce")
        normalized["Volume"] = pd.to_numeric(frame.get("volume"), errors="coerce").fillna(0.0)
        normalized.dropna(subset=["Open", "High", "Low", "Close"], inplace=True)
        return normalized

    @staticmethod
    def _map_interval(interval: str) -> int:
        mapping = {
            "1d": 24,
            "1h": 60,
        }
        if interval not in mapping:
            raise DataProviderError(f"Интервал {interval} пока не поддерживается для MOEX.")
        return mapping[interval]

    @staticmethod
    def _period_to_dates(period: str) -> tuple[date, date]:
        today = date.today()
        mapping = {
            "1mo": 31,
            "3mo": 92,
            "6mo": 183,
            "1y": 366,
            "2y": 732,
        }
        days = mapping.get(period, 366)
        return today - timedelta(days=days), today
