from __future__ import annotations

from datetime import datetime

import pandas as pd

from market_trader.app.data.data_provider import (
    DataProviderError,
    HistoryRequest,
    MarketDataProvider,
    QuoteRequest,
    QuoteSnapshot,
)
from market_trader.app.data.security_master import SecurityMaster
from market_trader.app.data.unified_market_data import UnifiedMarketDataService


class DummyProvider(MarketDataProvider):
    def __init__(
        self,
        provider_key: str,
        frame: pd.DataFrame | None = None,
        quote: QuoteSnapshot | None = None,
        error: str | None = None,
    ) -> None:
        self.provider_key = provider_key
        self.frame = frame
        self.quote = quote
        self.error = error

    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        if self.error:
            raise DataProviderError(self.error)
        return self.frame if self.frame is not None else pd.DataFrame()

    def get_quote(self, request: QuoteRequest) -> QuoteSnapshot:
        if self.error:
            raise DataProviderError(self.error)
        if self.quote is not None:
            return self.quote
        return super().get_quote(request)


def test_unified_market_data_falls_back_to_next_provider():
    frame = pd.DataFrame(
        {
            "Open": [100.0, 101.0],
            "High": [102.0, 103.0],
            "Low": [99.0, 100.0],
            "Close": [101.0, 102.0],
            "Volume": [1000, 1200],
        }
    )
    service = UnifiedMarketDataService(
        providers={
            "moex": DummyProvider(provider_key="moex", error="primary failed"),
            "yfinance": DummyProvider(provider_key="yfinance", frame=frame),
        },
        security_master=SecurityMaster(),
    )

    result = service.get_history(HistoryRequest(ticker="SBER.ME", period="1mo", interval="1d"))

    assert not result.empty
    assert float(result["Close"].iloc[-1]) == 102.0
    assert service.get_last_resolution("SBER.ME", "history").provider_key == "yfinance"


def test_unified_market_data_returns_quote_and_normalized_ticker():
    service = UnifiedMarketDataService(
        providers={
            "coingecko": DummyProvider(
                provider_key="coingecko",
                quote=QuoteSnapshot(
                    ticker="bitcoin",
                    price=68000.0,
                    provider_key="coingecko",
                    as_of=datetime(2026, 4, 27, 12, 0, 0),
                    currency="USD",
                    market_state="live",
                ),
            ),
            "yfinance": DummyProvider(provider_key="yfinance", error="fallback should not be used"),
        },
        security_master=SecurityMaster(),
    )

    quote = service.get_quote(QuoteRequest(ticker="BTC-USD"))

    assert quote.ticker == "BTC-USD"
    assert quote.provider_key == "coingecko"
    assert quote.currency == "USD"
    assert quote.price == 68000.0
    assert service.get_provider_chain("BTC-USD")[0] == "coingecko"
