from __future__ import annotations

from dataclasses import dataclass

from market_trader.app.data.asset_catalog import AssetCategory, AssetOption, get_catalog


@dataclass(frozen=True)
class SecurityMasterRecord:
    ticker: str
    name: str
    market: str
    instrument_type: str
    summary: str
    category_key: str
    category_label: str
    exchange: str
    currency: str
    lot_size: int
    price_step: float
    provider_symbols: dict[str, str]
    provider_priority: tuple[str, ...]


def _provider_priority_for_asset(asset: AssetOption) -> tuple[str, ...]:
    if asset.market == "Россия":
        return ("moex", "yfinance")
    if asset.instrument_type == "Криптовалюта":
        return ("coingecko", "yfinance")
    if asset.instrument_type in {"Валюта", "Металл"} or asset.market in {"FX", "Товары"}:
        return ("twelvedata", "yfinance")
    return ("yfinance",)


def _exchange_for_asset(asset: AssetOption) -> str:
    if asset.market == "Россия":
        return "MOEX"
    if asset.market == "США":
        return "NASDAQ/NYSE"
    if asset.market == "Европа":
        return "XETRA"
    if asset.market == "Великобритания":
        return "LSE"
    if asset.market == "FX":
        return "OTC FX"
    if asset.market == "Крипто":
        return "Crypto"
    if asset.market == "Товары":
        return "Commodities"
    return asset.market


def _currency_for_asset(asset: AssetOption) -> str:
    if asset.market == "Россия":
        return "RUB"
    if asset.market == "США":
        return "USD"
    if asset.market == "Европа":
        return "EUR"
    if asset.market == "Великобритания":
        return "GBP"
    if asset.market == "Крипто":
        return "USD"
    if asset.instrument_type == "Металл":
        return "USD"
    if asset.instrument_type == "Валюта":
        if "=" in asset.ticker:
            base = asset.ticker.split("=")[0]
            if len(base) >= 3:
                return base[-3:]
        return "USD"
    return "USD"


def _provider_symbols_for_asset(asset: AssetOption) -> dict[str, str]:
    coingecko_ids = {
        "BTC-USD": "bitcoin",
        "ETH-USD": "ethereum",
        "SOL-USD": "solana",
        "BNB-USD": "binancecoin",
        "XRP-USD": "ripple",
    }

    symbols = {"yfinance": asset.ticker}
    if asset.market == "Россия":
        symbols["moex"] = asset.ticker.split(".")[0]
    if asset.instrument_type == "Криптовалюта":
        symbols["coingecko"] = coingecko_ids.get(asset.ticker, asset.ticker.split("-")[0].lower())
    if asset.instrument_type in {"Валюта", "Металл"} or asset.market in {"FX", "Товары"}:
        symbols["twelvedata"] = asset.ticker.replace("=X", "").replace("=F", "")
    return symbols


class SecurityMaster:
    def __init__(self, categories: tuple[AssetCategory, ...] | None = None) -> None:
        self.categories = categories or get_catalog()
        self._records_by_ticker: dict[str, SecurityMasterRecord] = {}
        for category in self.categories:
            for asset in category.assets:
                self._records_by_ticker[asset.ticker] = SecurityMasterRecord(
                    ticker=asset.ticker,
                    name=asset.name,
                    market=asset.market,
                    instrument_type=asset.instrument_type,
                    summary=asset.summary,
                    category_key=category.key,
                    category_label=category.label,
                    exchange=_exchange_for_asset(asset),
                    currency=_currency_for_asset(asset),
                    lot_size=1,
                    price_step=0.01,
                    provider_symbols=_provider_symbols_for_asset(asset),
                    provider_priority=_provider_priority_for_asset(asset),
                )

    def get(self, ticker: str) -> SecurityMasterRecord | None:
        return self._records_by_ticker.get(ticker)

    def require(self, ticker: str) -> SecurityMasterRecord:
        record = self.get(ticker)
        if record is None:
            raise KeyError(f"Ticker {ticker} is not registered in the security master.")
        return record

    def all_records(self) -> tuple[SecurityMasterRecord, ...]:
        return tuple(self._records_by_ticker.values())

    def resolve_provider_symbol(self, ticker: str, provider_key: str) -> str:
        record = self.require(ticker)
        return record.provider_symbols.get(provider_key, ticker)

    def search(self, text: str) -> tuple[SecurityMasterRecord, ...]:
        normalized = text.strip().lower()
        if not normalized:
            return self.all_records()
        return tuple(
            record
            for record in self._records_by_ticker.values()
            if normalized in record.ticker.lower() or normalized in record.name.lower()
        )

    def list_by_category(self, category_key: str) -> tuple[SecurityMasterRecord, ...]:
        return tuple(
            record for record in self._records_by_ticker.values() if record.category_key == category_key
        )
