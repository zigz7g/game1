from __future__ import annotations

import numpy as np
import pandas as pd


def max_drawdown(equity_curve: pd.Series) -> float:
    rolling_peak = equity_curve.cummax()
    drawdown = equity_curve / rolling_peak - 1
    return abs(float(drawdown.min())) if not drawdown.empty else 0.0


def sharpe_ratio(returns: pd.Series) -> float:
    if returns.std() == 0 or returns.empty:
        return 0.0
    return float(np.sqrt(252) * returns.mean() / returns.std())
