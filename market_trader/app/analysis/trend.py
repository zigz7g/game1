from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class TrendSnapshot:
    direction: str
    strength: float
    momentum_score: float
    volatility_pressure: float
    breakout_bias: float


def evaluate_trend(frame: pd.DataFrame) -> TrendSnapshot:
    latest = frame.iloc[-1]

    trend_strength = float(np.clip(abs(latest.get("trend_strength", 0.0)) * 28, 0.0, 1.0))
    trend_slope = float(np.clip(abs(latest.get("trend_slope_5", 0.0)) * 25, 0.0, 1.0))
    strength = float(np.clip(trend_strength * 0.65 + trend_slope * 0.35, 0.0, 1.0))

    price_vs_band = float(latest.get("price_vs_bb", 0.0))
    macd_hist = float(latest.get("macd_hist", 0.0))
    rsi_value = float(latest.get("rsi", 50.0))
    momentum_score = float(
        np.clip(
            (0.5 + price_vs_band * 8) * 0.35
            + (0.5 + np.sign(macd_hist) * min(abs(macd_hist) * 4, 0.5)) * 0.35
            + (1 - min(abs(rsi_value - 55) / 55, 1.0)) * 0.30,
            0.0,
            1.0,
        )
    )

    volatility_pressure = float(
        np.clip(
            latest.get("volatility_20", 0.0) * 1.4 + latest.get("atr_pct", 0.0) * 4.5,
            0.0,
            1.0,
        )
    )
    breakout_bias = float(np.clip(0.5 + price_vs_band * 6, 0.0, 1.0))

    if latest.get("sma_fast", 0.0) > latest.get("sma_slow", 0.0) and price_vs_band > -0.02:
        direction = "up"
    elif latest.get("sma_fast", 0.0) < latest.get("sma_slow", 0.0) and price_vs_band < 0.02:
        direction = "down"
    else:
        direction = "sideways"

    return TrendSnapshot(
        direction=direction,
        strength=strength,
        momentum_score=momentum_score,
        volatility_pressure=volatility_pressure,
        breakout_bias=breakout_bias,
    )
