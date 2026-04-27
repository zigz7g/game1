from __future__ import annotations

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.risk.risk_manager import RiskAssessment
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.strategies.strategy_modes import ModeSettings
from market_trader.app.ux.decision_mapper import SimplifiedDecision, map_decision
from market_trader.app.ux.explanation_builder import build_explanation


class FinalDecisionAgent:
    def analyze(
        self,
        asset: str,
        evaluation: StrategyEvaluation,
        risk: RiskAssessment,
        backtest: BacktestResult,
        mode_settings: ModeSettings,
        start_capital: float,
        has_position: bool = False,
    ) -> SimplifiedDecision:
        decision = map_decision(
            asset=asset,
            evaluation=evaluation,
            risk=risk,
            mode_settings=mode_settings,
            backtest=backtest,
            start_capital=start_capital,
            has_position=has_position,
        )
        decision.simple_explanation = build_explanation(evaluation, risk, backtest)
        return decision
