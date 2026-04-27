from __future__ import annotations

import numpy as np
import pandas as pd

from market_trader.app.analysis.indicators import add_indicators
from market_trader.app.analysis.trend import evaluate_trend
from market_trader.app.strategies.base_strategy import BaseStrategy, StrategyEvaluation


class MovingAverageStrategy(BaseStrategy):
    name = "moving_average_crossover"

    def generate_signals(self, data: pd.DataFrame) -> StrategyEvaluation:
        frame = add_indicators(
            data,
            fast_window=self.mode_settings.fast_window,
            slow_window=self.mode_settings.slow_window,
        )
        frame = frame.dropna().copy()
        if frame.empty:
            raise ValueError("Недостаточно данных для расчета стратегии.")

        frame["position"] = (frame["sma_fast"] > frame["sma_slow"]).astype(int)
        frame["signal"] = frame["position"].diff().fillna(0)

        latest = frame.iloc[-1]
        trend = evaluate_trend(frame)

        rsi_value = float(latest["rsi"])
        macd_line = float(latest["macd"])
        macd_signal = float(latest["macd_signal"])
        macd_hist = float(latest["macd_hist"])
        atr_pct = float(latest["atr_pct"]) if pd.notna(latest["atr_pct"]) else 0.0
        bb_width = float(latest["bb_width"]) if pd.notna(latest["bb_width"]) else 0.0
        volume_ratio = float(latest["volume_ratio"]) if pd.notna(latest["volume_ratio"]) else 1.0

        macd_alignment = 1.0 if macd_line >= macd_signal else 0.0
        volume_support = float(np.clip(volume_ratio / 1.6, 0.3, 1.0))
        pullback_factor = float(np.clip(1 - max(0.0, -float(latest["price_vs_bb"])) / max(self.mode_settings.pullback_tolerance, 0.01), 0.0, 1.0))
        volatility_penalty = float(
            np.clip(
                trend.volatility_pressure * self.mode_settings.volatility_weight
                + max(0.0, atr_pct - self.mode_settings.volatility_limit / 5),
                0.0,
                0.9,
            )
        )
        rsi_balance = float(np.clip(1 - min(abs(rsi_value - 55) / 55, 1.0), 0.0, 1.0))

        confidence = float(
            np.clip(
                0.16
                + trend.strength * self.mode_settings.trend_weight
                + trend.momentum_score * self.mode_settings.momentum_weight
                + macd_alignment * 0.10
                + volume_support * 0.08
                + pullback_factor * 0.08
                + rsi_balance * 0.08
                - volatility_penalty,
                0.05,
                0.95,
            )
        )

        signal_strength = float(
            np.clip(
                trend.strength * 0.40
                + trend.breakout_bias * 0.25
                + volume_support * 0.10
                + max(macd_hist, -0.08) * 2.2
                + (0.08 - min(bb_width, 0.08)) * 1.2,
                0.0,
                1.0,
            )
        )

        bearish_pressure = float(
            np.clip(
                (1 - trend.breakout_bias) * 0.35
                + (0.0 if macd_line >= macd_signal else 0.20)
                + min(max(rsi_value - 68, 0.0) / 32, 0.20)
                + min(volatility_penalty, 0.20),
                0.0,
                1.0,
            )
        )

        if trend.direction == "up" and confidence >= self.mode_settings.min_confidence:
            latest_signal = 1
        elif trend.direction == "down" and bearish_pressure >= 0.35:
            latest_signal = -1
        else:
            latest_signal = 0

        notes: dict[str, float | str] = {
            "close": float(latest["Close"]),
            "sma_fast": float(latest["sma_fast"]),
            "sma_slow": float(latest["sma_slow"]),
            "ema_fast": float(latest["ema_fast"]),
            "ema_slow": float(latest["ema_slow"]),
            "rsi": rsi_value,
            "macd": macd_line,
            "macd_signal": macd_signal,
            "macd_hist": macd_hist,
            "volatility_20": float(latest["volatility_20"]) if pd.notna(latest["volatility_20"]) else 0.0,
            "atr": float(latest["atr"]) if pd.notna(latest["atr"]) else 0.0,
            "atr_pct": atr_pct,
            "bb_upper": float(latest["bb_upper"]),
            "bb_middle": float(latest["bb_middle"]),
            "bb_lower": float(latest["bb_lower"]),
            "bb_width": bb_width,
            "volume_ratio": volume_ratio,
            "trend_strength_value": trend.strength,
            "momentum_score": trend.momentum_score,
            "volatility_pressure": trend.volatility_pressure,
            "breakout_bias": trend.breakout_bias,
            "trend_state": trend.direction,
            "signal_bucket": self._signal_bucket(confidence, signal_strength),
        }

        return StrategyEvaluation(
            data=frame,
            latest_signal=latest_signal,
            confidence=confidence,
            signal_strength=signal_strength,
            trend_direction=trend.direction,
            notes=notes,
        )

    @staticmethod
    def _signal_bucket(confidence: float, signal_strength: float) -> str:
        score = confidence * 0.6 + signal_strength * 0.4
        if score >= 0.72:
            return "strong"
        if score >= 0.50:
            return "medium"
        return "weak"
