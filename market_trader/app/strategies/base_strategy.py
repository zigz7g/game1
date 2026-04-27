from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import pandas as pd

from market_trader.app.strategies.strategy_modes import ModeSettings


@dataclass
class StrategyEvaluation:
    data: pd.DataFrame
    latest_signal: int
    confidence: float
    signal_strength: float
    trend_direction: str
    notes: dict[str, float | str]


class BaseStrategy(ABC):
    name = "base"

    def __init__(self, mode_settings: ModeSettings) -> None:
        self.mode_settings = mode_settings

    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> StrategyEvaluation:
        raise NotImplementedError
