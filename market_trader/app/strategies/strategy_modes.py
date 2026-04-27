from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class StrategyMode(str, Enum):
    CAUTIOUS = "Осторожный"
    BALANCED = "Сбалансированный"
    AGGRESSIVE = "Агрессивный"


@dataclass(frozen=True)
class ModeSettings:
    key: str
    label: str
    description: str
    fast_window: int
    slow_window: int
    min_confidence: float
    max_position_pct: float
    stop_loss_pct: float
    take_profit_pct: float
    volatility_limit: float
    trend_weight: float
    momentum_weight: float
    volatility_weight: float
    pullback_tolerance: float


MODE_SETTINGS: dict[str, ModeSettings] = {
    "cautious": ModeSettings(
        key="cautious",
        label=StrategyMode.CAUTIOUS.value,
        description="Меньше риска, меньше сделок, спокойный режим.",
        fast_window=10,
        slow_window=30,
        min_confidence=0.62,
        max_position_pct=0.12,
        stop_loss_pct=0.05,
        take_profit_pct=0.12,
        volatility_limit=0.28,
        trend_weight=0.50,
        momentum_weight=0.22,
        volatility_weight=0.28,
        pullback_tolerance=0.08,
    ),
    "balanced": ModeSettings(
        key="balanced",
        label=StrategyMode.BALANCED.value,
        description="Средний риск, средняя потенциальная прибыль.",
        fast_window=8,
        slow_window=21,
        min_confidence=0.52,
        max_position_pct=0.20,
        stop_loss_pct=0.07,
        take_profit_pct=0.18,
        volatility_limit=0.40,
        trend_weight=0.42,
        momentum_weight=0.33,
        volatility_weight=0.25,
        pullback_tolerance=0.14,
    ),
    "aggressive": ModeSettings(
        key="aggressive",
        label=StrategyMode.AGGRESSIVE.value,
        description="Больше риска, больше сделок, высокая потенциальная прибыль.",
        fast_window=5,
        slow_window=13,
        min_confidence=0.42,
        max_position_pct=0.28,
        stop_loss_pct=0.10,
        take_profit_pct=0.24,
        volatility_limit=0.60,
        trend_weight=0.34,
        momentum_weight=0.46,
        volatility_weight=0.20,
        pullback_tolerance=0.24,
    ),
}


def get_mode_settings(mode_value: str) -> ModeSettings:
    normalized = mode_value.strip().lower()
    aliases = {
        StrategyMode.CAUTIOUS.value.lower(): "cautious",
        StrategyMode.BALANCED.value.lower(): "balanced",
        StrategyMode.AGGRESSIVE.value.lower(): "aggressive",
        "осторожно": "cautious",
        "сбалансированно": "balanced",
        "агрессивно": "aggressive",
        "cautious": "cautious",
        "balanced": "balanced",
        "aggressive": "aggressive",
    }
    return MODE_SETTINGS[aliases.get(normalized, "balanced")]
