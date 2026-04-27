from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    app_name: str = "Market Trader MVP"
    database_path: Path = PROJECT_ROOT / "market_trader.db"
    cache_dir: Path = PROJECT_ROOT / ".cache"
    default_period: str = "1y"
    default_interval: str = "1d"
    default_data_provider: str = "yfinance"
    default_balance: float = 100_000.0
    commission_rate: float = 0.001
    enable_live_trading: bool = False
    price_history_days: int = 180
    moex_enabled: bool = True
    twelvedata_api_key: str = ""
    coingecko_api_key: str = ""


def get_settings() -> Settings:
    settings = Settings(
        app_name=os.getenv("APP_NAME", Settings.app_name),
        database_path=Path(os.getenv("DATABASE_PATH", str(Settings.database_path))),
        cache_dir=Path(os.getenv("CACHE_DIR", str(Settings.cache_dir))),
        default_period=os.getenv("DEFAULT_PERIOD", Settings.default_period),
        default_interval=os.getenv("DEFAULT_INTERVAL", Settings.default_interval),
        default_data_provider=os.getenv("DEFAULT_DATA_PROVIDER", Settings.default_data_provider),
        default_balance=float(os.getenv("DEFAULT_BALANCE", Settings.default_balance)),
        commission_rate=float(os.getenv("COMMISSION_RATE", Settings.commission_rate)),
        enable_live_trading=os.getenv("ENABLE_LIVE_TRADING", "false").lower() == "true",
        moex_enabled=os.getenv("MOEX_ENABLED", str(Settings.moex_enabled)).lower() == "true",
        twelvedata_api_key=os.getenv("TWELVEDATA_API_KEY", ""),
        coingecko_api_key=os.getenv("COINGECKO_API_KEY", ""),
    )
    settings.cache_dir.mkdir(parents=True, exist_ok=True)
    return settings
