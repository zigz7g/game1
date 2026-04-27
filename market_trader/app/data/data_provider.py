from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

import pandas as pd


class DataProviderError(RuntimeError):
    """Raised when a market data provider cannot return data."""


@dataclass(frozen=True)
class HistoryRequest:
    ticker: str
    period: str = "1y"
    interval: str = "1d"
    provider_hint: str | None = None


@dataclass(frozen=True)
class QuoteRequest:
    ticker: str
    provider_hint: str | None = None


@dataclass(frozen=True)
class QuoteSnapshot:
    ticker: str
    price: float
    provider_key: str
    as_of: datetime
    currency: str | None = None
    previous_close: float | None = None
    market_state: str = "delayed"


@dataclass(frozen=True)
class ProviderResolution:
    ticker: str
    provider_key: str
    request_kind: str
    as_of: datetime


class MarketDataProvider(ABC):
    @abstractmethod
    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        raise NotImplementedError

    def get_quote(self, request: QuoteRequest) -> QuoteSnapshot:
        history = self.get_history(HistoryRequest(ticker=request.ticker, period="5d", interval="1d"))
        if history.empty:
            raise DataProviderError(f"No price data returned for {request.ticker}")

        price = float(history["Close"].iloc[-1])
        previous_close = float(history["Close"].iloc[-2]) if len(history.index) > 1 else None
        as_of = history.index[-1].to_pydatetime() if hasattr(history.index[-1], "to_pydatetime") else datetime.utcnow()
        provider_key = getattr(self, "provider_key", "unknown")
        return QuoteSnapshot(
            ticker=request.ticker,
            price=price,
            provider_key=provider_key,
            as_of=as_of,
            previous_close=previous_close,
        )

    def get_latest_price(self, ticker: str) -> float:
        return self.get_quote(QuoteRequest(ticker=ticker)).price
