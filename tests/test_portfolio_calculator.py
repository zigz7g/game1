from __future__ import annotations

from market_trader.app.agents.market_scan_agent import MarketScanRow
from market_trader.app.portfolio.portfolio_calculator import PortfolioCalculator
from market_trader.app.strategies.strategy_modes import get_mode_settings


def test_portfolio_calculator_prefers_buy_signals():
    rows = [
        MarketScanRow("Сбербанк", "SBER.ME", "BUY", "Можно купить", 72, "Средний", "Цена растет.", "Сбалансированный", 310.0),
        MarketScanRow("Газпром", "GAZP.ME", "HOLD", "Лучше подождать", 54, "Средний", "Сигнал слабее.", "Сбалансированный", 160.0),
        MarketScanRow("Золото", "GC=F", "AVOID", "Не покупать", 41, "Высокий", "Слишком нервно.", "Сбалансированный", 2300.0),
    ]
    calculator = PortfolioCalculator()

    plan = calculator.calculate_plan(
        rows=rows,
        mode_settings=get_mode_settings("balanced"),
        capital=100_000.0,
        source_scope="Популярное",
        max_positions=3,
    )

    assert len(plan.allocations) >= 1
    assert plan.allocations[0].ticker == "SBER.ME"
    assert plan.reserve_cash > 0
