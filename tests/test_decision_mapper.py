from __future__ import annotations

import pandas as pd

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.risk.risk_manager import RiskAssessment
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.strategies.strategy_modes import get_mode_settings
from market_trader.app.ux.decision_mapper import map_decision


def test_map_decision_returns_buy_for_positive_signal():
    evaluation = StrategyEvaluation(
        data=pd.DataFrame(),
        latest_signal=1,
        confidence=0.75,
        signal_strength=0.8,
        trend_direction="up",
        notes={"close": 100.0},
    )
    risk = RiskAssessment(
        level="medium",
        allow_trade=True,
        max_position_pct=0.1,
        warning="warning",
        recent_volatility=0.2,
        reason="reason",
    )
    backtest = BacktestResult(
        final_capital=110000.0,
        pnl=10000.0,
        return_pct=10.0,
        max_drawdown_pct=4.0,
        trades=5,
        win_rate_pct=60.0,
        avg_win_pct=4.0,
        avg_loss_pct=-2.0,
        sharpe=1.2,
        buy_hold_return_pct=6.0,
        strategy_vs_hold_pct=4.0,
        equity_curve=pd.Series([100000.0, 110000.0]),
        evaluation=evaluation,
    )

    decision = map_decision(
        asset="SBER.ME",
        evaluation=evaluation,
        risk=risk,
        mode_settings=get_mode_settings("balanced"),
        backtest=backtest,
        start_capital=100000.0,
    )

    assert decision.decision == "BUY"
