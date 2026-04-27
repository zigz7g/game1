from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AssetOption:
    ticker: str
    name: str
    market: str
    instrument_type: str
    summary: str


@dataclass(frozen=True)
class AssetCategory:
    key: str
    label: str
    assets: tuple[AssetOption, ...]


CATALOG: tuple[AssetCategory, ...] = (
    AssetCategory(
        key="popular",
        label="Популярное",
        assets=(
            AssetOption("SBER.ME", "Сбербанк", "Россия", "Акция", "Крупная российская акция с высокой узнаваемостью."),
            AssetOption("GAZP.ME", "Газпром", "Россия", "Акция", "Одна из самых популярных бумаг для наблюдения."),
            AssetOption("AAPL", "Apple", "США", "Акция", "Один из самых известных технологических лидеров."),
            AssetOption("NVDA", "NVIDIA", "США", "Акция", "Сильный технологический актив с заметными движениями."),
            AssetOption("GC=F", "Золото", "Товары", "Металл", "Защитный актив, за которым часто следят в турбулентность."),
            AssetOption("BTC-USD", "Bitcoin", "Крипто", "Криптовалюта", "Самая популярная криптовалюта с высоким риском."),
        ),
    ),
    AssetCategory(
        key="russia",
        label="Российские акции",
        assets=(
            AssetOption("SBER.ME", "Сбербанк", "Россия", "Акция", "Крупный банк, часто используется как ориентир по рынку."),
            AssetOption("GAZP.ME", "Газпром", "Россия", "Акция", "Крупная сырьевая компания."),
            AssetOption("LKOH.ME", "Лукойл", "Россия", "Акция", "Одна из ключевых нефтяных бумаг."),
            AssetOption("ROSN.ME", "Роснефть", "Россия", "Акция", "Крупный нефтегазовый актив."),
            AssetOption("NVTK.ME", "Новатэк", "Россия", "Акция", "Газовый актив с хорошей ликвидностью."),
            AssetOption("TATN.ME", "Татнефть", "Россия", "Акция", "Популярная нефтяная бумага."),
            AssetOption("MGNT.ME", "Магнит", "Россия", "Акция", "Потребительский сектор."),
            AssetOption("VTBR.ME", "ВТБ", "Россия", "Акция", "Популярная банковская бумага для наблюдения."),
        ),
    ),
    AssetCategory(
        key="usa",
        label="Акции США",
        assets=(
            AssetOption("AAPL", "Apple", "США", "Акция", "Технологический лидер с понятной историей движения."),
            AssetOption("MSFT", "Microsoft", "США", "Акция", "Крупная стабильная тех-компания."),
            AssetOption("NVDA", "NVIDIA", "США", "Акция", "Актив с сильным импульсом и заметной волатильностью."),
            AssetOption("AMZN", "Amazon", "США", "Акция", "Крупный e-commerce и cloud игрок."),
            AssetOption("GOOGL", "Alphabet", "США", "Акция", "Одна из ключевых бигтех-компаний."),
            AssetOption("META", "Meta", "США", "Акция", "Популярный тех-актив с резкими движениями."),
            AssetOption("TSLA", "Tesla", "США", "Акция", "Очень волатильная бумага для активных сценариев."),
            AssetOption("JPM", "JPMorgan", "США", "Акция", "Крупный банк для более спокойного наблюдения."),
        ),
    ),
    AssetCategory(
        key="indexes",
        label="Индексы",
        assets=(
            AssetOption("^GSPC", "S&P 500", "США", "Индекс", "Широкий американский рынок."),
            AssetOption("^IXIC", "NASDAQ", "США", "Индекс", "Технологический индекс США."),
            AssetOption("^DJI", "Dow Jones", "США", "Индекс", "Классический индекс крупных компаний США."),
            AssetOption("^RUT", "Russell 2000", "США", "Индекс", "Индекс компаний малой капитализации."),
            AssetOption("^GDAXI", "DAX", "Европа", "Индекс", "Крупные компании Германии."),
            AssetOption("^FTSE", "FTSE 100", "Великобритания", "Индекс", "Индекс крупнейших британских компаний."),
        ),
    ),
    AssetCategory(
        key="metals",
        label="Металлы",
        assets=(
            AssetOption("GC=F", "Золото", "Товары", "Металл", "Защитный актив, часто интересен в тревожный рынок."),
            AssetOption("SI=F", "Серебро", "Товары", "Металл", "Более подвижный металл, чем золото."),
            AssetOption("PL=F", "Платина", "Товары", "Металл", "Нишевый металл с собственной динамикой."),
            AssetOption("PA=F", "Палладий", "Товары", "Металл", "Волатильный металл с промышленной спецификой."),
            AssetOption("HG=F", "Медь", "Товары", "Металл", "Часто используется как индикатор промышленного спроса."),
        ),
    ),
    AssetCategory(
        key="fx",
        label="Валюта",
        assets=(
            AssetOption("EURUSD=X", "EUR/USD", "FX", "Валюта", "Одна из самых популярных валютных пар."),
            AssetOption("GBPUSD=X", "GBP/USD", "FX", "Валюта", "Популярная пара с более резкими движениями."),
            AssetOption("JPY=X", "USD/JPY", "FX", "Валюта", "Классическая валютная пара для наблюдения."),
            AssetOption("RUB=X", "USD/RUB", "FX", "Валюта", "Курс доллара к рублю."),
            AssetOption("CNY=X", "USD/CNY", "FX", "Валюта", "Пара для оценки динамики доллара к юаню."),
        ),
    ),
    AssetCategory(
        key="crypto",
        label="Криптовалюты",
        assets=(
            AssetOption("BTC-USD", "Bitcoin", "Крипто", "Криптовалюта", "Самая популярная и самая отслеживаемая криптовалюта."),
            AssetOption("ETH-USD", "Ethereum", "Крипто", "Криптовалюта", "Вторая по популярности криптовалюта."),
            AssetOption("SOL-USD", "Solana", "Крипто", "Криптовалюта", "Более резкие движения, чем у крупных монет."),
            AssetOption("BNB-USD", "BNB", "Крипто", "Криптовалюта", "Крупный криптоактив."),
            AssetOption("XRP-USD", "XRP", "Крипто", "Криптовалюта", "Популярный актив с повышенной волатильностью."),
        ),
    ),
)


def get_catalog() -> tuple[AssetCategory, ...]:
    return CATALOG


def get_asset_by_ticker(ticker: str) -> AssetOption | None:
    for category in CATALOG:
        for asset in category.assets:
            if asset.ticker == ticker:
                return asset
    return None
