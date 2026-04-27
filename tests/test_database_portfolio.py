from __future__ import annotations

from pathlib import Path

from market_trader.app.portfolio.models import PortfolioAllocation, PortfolioPlan
from market_trader.app.storage.database import Database


def test_database_saves_and_restores_latest_portfolio_plan(tmp_path: Path):
    database = Database(tmp_path / "portfolio.db", default_balance=100_000.0)
    plan = PortfolioPlan(
        capital=100_000.0,
        investable_capital=80_000.0,
        reserve_cash=20_000.0,
        mode_label="Сбалансированный",
        source_scope="Популярное | режим: Сбалансированный",
        allocations=(
            PortfolioAllocation(
                asset_name="Сбербанк",
                ticker="SBER.ME",
                decision_text="Можно купить",
                target_weight=0.25,
                target_amount=25_000.0,
                estimated_units=80.0,
                current_amount=0.0,
                delta_amount=25_000.0,
                risk_level="Средний",
                note="Основная идея.",
            ),
        ),
        warnings=("Держать часть денег в резерве.",),
        summary="Тестовое описание плана.",
    )

    database.save_portfolio_plan(plan)
    restored = database.load_latest_portfolio_plan()

    assert restored is not None
    assert restored.mode_label == "Сбалансированный"
    assert restored.allocations[0].ticker == "SBER.ME"
    assert restored.allocations[0].decision_text == "Можно купить"
