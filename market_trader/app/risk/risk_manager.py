from __future__ import annotations

from dataclasses import dataclass

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.strategies.strategy_modes import ModeSettings


@dataclass
class RiskAssessment:
    level: str
    allow_trade: bool
    max_position_pct: float
    warning: str
    recent_volatility: float
    reason: str


class RiskManager:
    def assess(
        self,
        evaluation: StrategyEvaluation,
        backtest: BacktestResult,
        mode_settings: ModeSettings,
    ) -> RiskAssessment:
        recent_volatility = float(evaluation.notes.get("volatility_20", 0.0))
        drawdown = backtest.max_drawdown_pct / 100
        confidence_penalty = max(0.0, mode_settings.min_confidence - evaluation.confidence)
        score = recent_volatility * 0.55 + drawdown * 0.30 + confidence_penalty * 0.90

        if score < 0.20:
            level = "low"
            reason = "Цена движется спокойно, а просадка на истории пока умеренная."
        elif score < 0.38:
            level = "medium"
            reason = "Есть шанс роста, но цена может заметно откатиться."
        else:
            level = "high"
            reason = "Цена прыгает сильнее обычного, риск убытка выше."

        allow_trade = evaluation.latest_signal > 0 and evaluation.confidence >= mode_settings.min_confidence
        if level == "high" and mode_settings.key == "cautious":
            allow_trade = False

        warning = "Это не гарантия прибыли. Не вкладывайте все деньги сразу."
        if level == "high":
            warning = "Риск высокий. Лучше начать с тестового режима и небольшой виртуальной позиции."
        elif backtest.return_pct < 0:
            warning = "На истории стратегия уже уходила в минус. Проверьте результат в тестовом режиме."

        position_size = mode_settings.max_position_pct
        if level == "high":
            position_size *= 0.5
        elif level == "medium":
            position_size *= 0.8

        return RiskAssessment(
            level=level,
            allow_trade=allow_trade,
            max_position_pct=position_size,
            warning=warning,
            recent_volatility=recent_volatility,
            reason=reason,
        )
