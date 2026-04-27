from __future__ import annotations

from datetime import datetime

from market_trader.app.data.data_provider import (
    DataProviderError,
    HistoryRequest,
    MarketDataProvider,
    ProviderResolution,
    QuoteRequest,
    QuoteSnapshot,
)
from market_trader.app.data.providers.coingecko_provider import CoinGeckoProvider
from market_trader.app.data.providers.moex_provider import MoexProvider
from market_trader.app.data.providers.twelvedata_provider import TwelveDataProvider
from market_trader.app.data.providers.yfinance_provider import YFinanceProvider
from market_trader.app.data.security_master import SecurityMaster, SecurityMasterRecord


class UnifiedMarketDataService(MarketDataProvider):
    def __init__(
        self,
        providers: dict[str, MarketDataProvider],
        security_master: SecurityMaster,
        default_provider_key: str = "yfinance",
    ) -> None:
        self.providers = providers
        self.security_master = security_master
        self.default_provider_key = default_provider_key
        self._last_resolution: dict[tuple[str, str], ProviderResolution] = {}

    def get_history(self, request: HistoryRequest):
        provider_chain = self._provider_chain(request.ticker, request.provider_hint)
        errors: list[str] = []

        for provider_key in provider_chain:
            provider = self.providers.get(provider_key)
            if provider is None:
                continue
            try:
                provider_request = HistoryRequest(
                    ticker=self._provider_symbol(request.ticker, provider_key),
                    period=request.period,
                    interval=request.interval,
                    provider_hint=provider_key,
                )
                result = provider.get_history(provider_request)
                self._remember_resolution(request.ticker, provider_key, "history")
                return result
            except DataProviderError as error:
                errors.append(f"{provider_key}: {error}")

        details = "; ".join(errors) if errors else "ни один подходящий источник не найден"
        raise DataProviderError(
            f"Не удалось получить данные по {request.ticker}. Проверенные источники: {details}."
        )

    def get_quote(self, request: QuoteRequest) -> QuoteSnapshot:
        provider_chain = self._provider_chain(request.ticker, request.provider_hint)
        errors: list[str] = []

        for provider_key in provider_chain:
            provider = self.providers.get(provider_key)
            if provider is None:
                continue
            try:
                provider_request = QuoteRequest(
                    ticker=self._provider_symbol(request.ticker, provider_key),
                    provider_hint=provider_key,
                )
                quote = provider.get_quote(provider_request)
                self._remember_resolution(request.ticker, provider_key, "quote")
                record = self.security_master.get(request.ticker)
                return QuoteSnapshot(
                    ticker=request.ticker,
                    price=quote.price,
                    provider_key=provider_key,
                    as_of=quote.as_of,
                    currency=record.currency if record is not None else quote.currency,
                    previous_close=quote.previous_close,
                    market_state=quote.market_state,
                )
            except DataProviderError as error:
                errors.append(f"{provider_key}: {error}")

        details = "; ".join(errors) if errors else "ни один подходящий источник не найден"
        raise DataProviderError(
            f"Не удалось получить текущую цену по {request.ticker}. Проверенные источники: {details}."
        )

    def get_security(self, ticker: str) -> SecurityMasterRecord | None:
        return self.security_master.get(ticker)

    def get_provider_chain(self, ticker: str) -> tuple[str, ...]:
        record = self.security_master.get(ticker)
        if record is not None:
            return record.provider_priority
        return (self.default_provider_key,)

    def get_last_resolution(self, ticker: str, request_kind: str = "history") -> ProviderResolution | None:
        return self._last_resolution.get((ticker, request_kind))

    def _provider_chain(self, ticker: str, provider_hint: str | None = None) -> tuple[str, ...]:
        if provider_hint:
            return (provider_hint,)

        record = self.security_master.get(ticker)
        if record is not None:
            return record.provider_priority
        return (self.default_provider_key,)

    def _provider_symbol(self, ticker: str, provider_key: str) -> str:
        try:
            return self.security_master.resolve_provider_symbol(ticker, provider_key)
        except KeyError:
            return ticker

    def _remember_resolution(self, ticker: str, provider_key: str, request_kind: str) -> None:
        self._last_resolution[(ticker, request_kind)] = ProviderResolution(
            ticker=ticker,
            provider_key=provider_key,
            request_kind=request_kind,
            as_of=datetime.now(),
        )


def build_default_market_data_service(cache, settings) -> UnifiedMarketDataService:
    security_master = SecurityMaster()
    providers: dict[str, MarketDataProvider] = {
        "yfinance": YFinanceProvider(cache=cache),
        "moex": MoexProvider(
            cache=cache,
            enabled=getattr(settings, "moex_enabled", False),
        ),
        "coingecko": CoinGeckoProvider(
            cache=cache,
            api_key=getattr(settings, "coingecko_api_key", None),
            enabled=True,
        ),
        "twelvedata": TwelveDataProvider(
            api_key=getattr(settings, "twelvedata_api_key", None),
            enabled=bool(getattr(settings, "twelvedata_api_key", "")),
        ),
    }
    return UnifiedMarketDataService(
        providers=providers,
        security_master=security_master,
        default_provider_key=getattr(settings, "default_data_provider", "yfinance"),
    )
