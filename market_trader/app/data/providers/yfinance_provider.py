from __future__ import annotations

import io
from contextlib import redirect_stderr, redirect_stdout

import pandas as pd
import yfinance as yf

from market_trader.app.data.cache import DataFrameCache
from market_trader.app.data.data_provider import DataProviderError, HistoryRequest
from market_trader.app.data.providers.base_provider import RoutedMarketDataProvider


class YFinanceProvider(RoutedMarketDataProvider):
    provider_key = "yfinance"

    def __init__(self, cache: DataFrameCache | None = None) -> None:
        self.cache = cache

    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        cache_key = f"{self.provider_key}_{request.ticker}_{request.period}_{request.interval}"
        if self.cache:
            cached = self.cache.load(cache_key)
            if cached is not None and not cached.empty:
                return cached

        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                data = yf.download(
                    tickers=request.ticker,
                    period=request.period,
                    interval=request.interval,
                    progress=False,
                    auto_adjust=True,
                    threads=False,
                )
        except Exception as error:
            raise DataProviderError(
                "Не удалось получить данные с источника. Проверьте интернет или попробуйте позже."
            ) from error

        if data.empty:
            raise DataProviderError(
                f"По активу {request.ticker} пока не удалось получить историю цен. Проверьте тикер и попробуйте снова."
            )

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        normalized = data.copy()
        normalized.index = pd.to_datetime(normalized.index)
        normalized.sort_index(inplace=True)
        keep_columns = [
            column for column in ["Open", "High", "Low", "Close", "Volume"] if column in normalized.columns
        ]
        normalized = normalized[keep_columns].dropna()

        if normalized.empty or "Close" not in normalized.columns:
            raise DataProviderError(
                f"Данные по активу {request.ticker} пришли неполными. Лучше попробовать другой тикер или повторить позже."
            )

        if self.cache:
            self.cache.save(cache_key, normalized)

        return normalized
