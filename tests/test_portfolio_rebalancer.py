from __future__ import annotations

from market_trader.app.portfolio.models import PortfolioAllocation, PortfolioPlan
from market_trader.app.portfolio.rebalancer import PortfolioRebalancer
from market_trader.app.trading.portfolio import PortfolioSnapshot, Position


def test_rebalancer_builds_sell_then_buy_actions():
    plan = PortfolioPlan(
        capital=100_000.0,
        investable_capital=80_000.0,
        reserve_cash=20_000.0,
        mode_label="Сбалансированный",
        source_scope="Популярное",
        allocations=(
            PortfolioAllocation(
                asset_name="Сбербанк",
                ticker="SBER.ME",
                decision_text="Можно купить",
                target_weight=0.30,
                target_amount=30_000.0,
                estimated_units=100.0,
                current_amount=10_000.0,
                delta_amount=20_000.0,
                risk_level="Средний",
                note="Добрать позицию.",
            ),
            PortfolioAllocation(
                asset_name="Газпром",
                ticker="GAZP.ME",
                decision_text="Лучше подождать",
                target_weight=0.10,
                target_amount=10_000.0,
                estimated_units=50.0,
                current_amount=25_000.0,
                delta_amount=-15_000.0,
                risk_level="Средний",
                note="Сократить позицию.",
            ),
        ),
        warnings=(),
        summary="Тестовый план.",
    )
    snapshot = PortfolioSnapshot(
        cash=5_000.0,
        invested=35_000.0,
        total_value=40_000.0,
        pnl=0.0,
        positions=[
            Position("SBER.ME", 30.0, 300.0, 330.0, 9_900.0, 900.0),
            Position("GAZP.ME", 125.0, 200.0, 200.0, 25_000.0, 0.0),
        ],
    )

    report = PortfolioRebalancer().build_execution_report(
        plan=plan,
        snapshot=snapshot,
        latest_prices={"SBER.ME": 300.0, "GAZP.ME": 200.0},
    )

    assert any(action.side == "SELL" and action.ticker == "GAZP.ME" for action in report.actions)
    assert any(action.side == "BUY" and action.ticker == "SBER.ME" for action in report.actions)
