from __future__ import annotations

from market_trader.app.data.security_master import SecurityMaster


def test_security_master_assigns_provider_priority_by_asset_type():
    master = SecurityMaster()

    russia = master.require("SBER.ME")
    crypto = master.require("BTC-USD")
    us_stock = master.require("AAPL")

    assert russia.provider_priority[0] == "moex"
    assert crypto.provider_priority[0] == "coingecko"
    assert us_stock.provider_priority[0] == "yfinance"


def test_security_master_exposes_provider_symbols_and_metadata():
    master = SecurityMaster()

    sber = master.require("SBER.ME")
    btc = master.require("BTC-USD")

    assert sber.exchange == "MOEX"
    assert sber.currency == "RUB"
    assert master.resolve_provider_symbol("SBER.ME", "moex") == "SBER"
    assert master.resolve_provider_symbol("BTC-USD", "coingecko") == "bitcoin"


def test_security_master_searches_by_name_or_ticker():
    master = SecurityMaster()

    by_name = master.search("сбер")
    by_ticker = master.search("AAPL")

    assert any(record.ticker == "SBER.ME" for record in by_name)
    assert any(record.ticker == "AAPL" for record in by_ticker)
