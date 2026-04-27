from __future__ import annotations

import pandas as pd

from market_trader.app.analysis.indicators import add_indicators


def test_add_indicators_creates_expected_columns():
    frame = pd.DataFrame(
        {
            "Close": [100 + index for index in range(60)],
            "Open": [100 + index for index in range(60)],
            "High": [101 + index for index in range(60)],
            "Low": [99 + index for index in range(60)],
            "Volume": [1000 for _ in range(60)],
        }
    )

    result = add_indicators(frame, fast_window=5, slow_window=10)

    for column in [
        "sma_fast",
        "sma_slow",
        "ema_fast",
        "ema_slow",
        "rsi",
        "macd",
        "macd_signal",
        "bb_upper",
        "bb_middle",
        "bb_lower",
        "atr",
        "atr_pct",
        "volume_ratio",
        "trend_slope_5",
    ]:
        assert column in result.columns
