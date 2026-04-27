from __future__ import annotations

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.risk.risk_manager import RiskAssessment
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.ux.simple_texts import SIGNAL_TEXTS, TREND_TEXTS


def build_explanation(
    evaluation: StrategyEvaluation,
    risk: RiskAssessment,
    backtest: BacktestResult,
) -> str:
    trend_text = TREND_TEXTS.get(evaluation.trend_direction, TREND_TEXTS["sideways"])

    signal_bucket = str(evaluation.notes.get("signal_bucket", "weak"))
    signal_text = SIGNAL_TEXTS.get(signal_bucket, SIGNAL_TEXTS["weak"])

    rsi_value = float(evaluation.notes.get("rsi", 50.0))
    volatility_pressure = float(evaluation.notes.get("volatility_pressure", 0.0))
    breakout_bias = float(evaluation.notes.get("breakout_bias", 0.5))

    if breakout_bias >= 0.62:
        momentum_text = "Покупатели сейчас выглядят активнее обычного."
    elif breakout_bias <= 0.38:
        momentum_text = "Спрос пока выглядит слабее, поэтому спешить не стоит."
    else:
        momentum_text = "Рынок пока не показывает очень резкого преимущества одной стороны."

    if rsi_value >= 68:
        balance_text = "Актив уже заметно вырос, поэтому входить на всю сумму рискованнее."
    elif rsi_value <= 35:
        balance_text = "Актив недавно просел, возможен отскок, но риск все еще остается."
    else:
        balance_text = "Цена не выглядит слишком перегретой по последним движениям."

    if volatility_pressure >= 0.60:
        volatility_text = "Цена сейчас двигается нервно и может резко откатываться."
    elif volatility_pressure >= 0.35:
        volatility_text = "Колебания заметные, поэтому лучше не спешить с крупной позицией."
    else:
        volatility_text = "Цена ведет себя относительно спокойно."

    history_text = (
        "На истории стратегия вела себя устойчивее обычной покупки."
        if backtest.strategy_vs_hold_pct >= 0
        else "На истории простая покупка выглядела лучше частых действий."
    )
    return f"{trend_text} {signal_text} {momentum_text} {balance_text} {volatility_text} {risk.reason} {history_text}"
