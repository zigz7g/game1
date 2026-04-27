from __future__ import annotations

from market_trader.app.data.asset_catalog import get_asset_by_ticker, get_catalog


def test_catalog_has_categories_and_assets():
    catalog = get_catalog()
    assert len(catalog) >= 3
    assert any(category.assets for category in catalog)


def test_find_asset_by_ticker_returns_known_asset():
    asset = get_asset_by_ticker("SBER.ME")
    assert asset is not None
    assert asset.name == "Сбербанк"
