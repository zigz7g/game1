from __future__ import annotations

from abc import ABC

from market_trader.app.data.data_provider import MarketDataProvider


class RoutedMarketDataProvider(MarketDataProvider, ABC):
    provider_key = "base"
