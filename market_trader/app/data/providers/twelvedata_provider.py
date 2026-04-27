from __future__ import annotations

import pandas as pd

from market_trader.app.data.data_provider import DataProviderError, HistoryRequest
from market_trader.app.data.providers.base_provider import RoutedMarketDataProvider


class TwelveDataProvider(RoutedMarketDataProvider):
    provider_key = "twelvedata"

    def __init__(self, api_key: str | None = None, enabled: bool = False) -> None:
        self.api_key = api_key
        self.enabled = enabled

    def get_history(self, request: HistoryRequest) -> pd.DataFrame:
        if not self.enabled:
            raise DataProviderError(
                "Источник Twelve Data пока не подключен в этой сборке. Используется запасной источник данных."
            )
        raise DataProviderError(
            f"Источник Twelve Data для {request.ticker} пока не реализован полностью."
        )
