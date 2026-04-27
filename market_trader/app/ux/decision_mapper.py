from __future__ import annotations

from dataclasses import dataclass

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.risk.risk_manager import RiskAssessment
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.strategies.strategy_modes import ModeSettings
from market_trader.app.ux.simple_texts import DECISION_TEXTS, RISK_TEXTS


@dataclass
class SimplifiedDecision:
    asset: str
    decision: str
    decision_text: str
    growth_probability: int
    fall_probability: int
    risk_level: str
    strategy_mode: str
    suggested_action: str
    warning: str
    backtest_summary: str
    position_size_pct: float
    simple_explanation: str = ""


def build_backtest_summary(result: BacktestResult, start_capital: float) -> str:
    pnl_sign = "+" if result.pnl >= 0 else ""
    base = (
        f"Если бы эта стратегия работала на истории, результат был бы: "
        f"{pnl_sign}{result.pnl:,.0f} ₽ на {start_capital:,.0f} ₽."
    )
    if result.strategy_vs_hold_pct >= 0:
        return (
            f"{base} Стратегия выглядела лучше простой покупки на "
            f"{result.strategy_vs_hold_pct:.1f}%."
        )
    return (
        f"{base} Простая покупка выглядела лучше стратегии на "
        f"{abs(result.strategy_vs_hold_pct):.1f}%."
    )


def map_decision(
    asset: str,
    evaluation: StrategyEvaluation,
    risk: RiskAssessment,
    mode_settings: ModeSettings,
    backtest: BacktestResult,
    start_capital: float,
    has_position: bool = False,
) -> SimplifiedDecision:
    base_probability = int(round(evaluation.confidence * 100))
    growth_probability = max(5, min(95, base_probability if evaluation.latest_signal >= 0 else 100 - base_probability))
    fall_probability = 100 - growth_probability

    if evaluation.latest_signal > 0 and risk.allow_trade:
        decision = "BUY"
        suggested_action = "Купить небольшую часть свободного бюджета."
    elif evaluation.latest_signal < 0 and has_position:
        decision = "SELL"
        suggested_action = "Сократить позицию или зафиксировать результат в тестовом режиме."
    elif evaluation.latest_signal < 0:
        decision = "AVOID"
        suggested_action = "Пропустить сделку и дождаться более понятной ситуации."
    else:
        decision = "HOLD"
        suggested_action = "Пока не покупать и понаблюдать за сигналом."

    return SimplifiedDecision(
        asset=asset,
        decision=decision,
        decision_text=DECISION_TEXTS[decision],
        growth_probability=growth_probability,
        fall_probability=fall_probability,
        risk_level=RISK_TEXTS[risk.level],
        strategy_mode=mode_settings.label,
        suggested_action=suggested_action,
        warning=risk.warning,
        backtest_summary=build_backtest_summary(backtest, start_capital),
        position_size_pct=risk.max_position_pct,
    )
