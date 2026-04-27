from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gains = delta.clip(lower=0.0)
    losses = -delta.clip(upper=0.0)
    avg_gain = gains.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = losses.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    relative_strength = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + relative_strength))


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    macd_line = ema(series, span=fast) - ema(series, span=slow)
    signal_line = ema(macd_line, span=signal)
    histogram = macd_line - signal_line
    return pd.DataFrame(
        {
            "macd": macd_line,
            "macd_signal": signal_line,
            "macd_hist": histogram,
        }
    )


def bollinger_bands(series: pd.Series, window: int = 20, std_multiplier: float = 2.0) -> pd.DataFrame:
    middle_band = sma(series, window)
    rolling_std = series.rolling(window=window, min_periods=window).std()
    upper_band = middle_band + rolling_std * std_multiplier
    lower_band = middle_band - rolling_std * std_multiplier
    band_width = (upper_band - lower_band) / middle_band.replace(0, np.nan)
    return pd.DataFrame(
        {
            "bb_middle": middle_band,
            "bb_upper": upper_band,
            "bb_lower": lower_band,
            "bb_width": band_width,
        }
    )


def true_range(data: pd.DataFrame) -> pd.Series:
    previous_close = data["Close"].shift(1)
    intraday = data["High"] - data["Low"]
    high_to_close = (data["High"] - previous_close).abs()
    low_to_close = (data["Low"] - previous_close).abs()
    return pd.concat([intraday, high_to_close, low_to_close], axis=1).max(axis=1)


def atr(data: pd.DataFrame, period: int = 14) -> pd.Series:
    return true_range(data).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def add_indicators(data: pd.DataFrame, fast_window: int = 10, slow_window: int = 30) -> pd.DataFrame:
    frame = data.copy()
    close = frame["Close"]

    frame["sma_fast"] = sma(close, fast_window)
    frame["sma_slow"] = sma(close, slow_window)
    frame["ema_fast"] = ema(close, fast_window)
    frame["ema_slow"] = ema(close, slow_window)
    frame["rsi"] = rsi(close)

    macd_frame = macd(close)
    bollinger_frame = bollinger_bands(close)
    frame = frame.join(macd_frame).join(bollinger_frame)

    frame["atr"] = atr(frame)
    frame["atr_pct"] = frame["atr"] / close.replace(0, np.nan)
    frame["daily_return"] = close.pct_change().fillna(0.0)
    frame["volatility_20"] = frame["daily_return"].rolling(20, min_periods=10).std() * np.sqrt(252)
    frame["trend_strength"] = (frame["sma_fast"] - frame["sma_slow"]) / close.replace(0, np.nan)
    frame["trend_slope_5"] = frame["sma_fast"].pct_change(periods=5)
    frame["price_vs_bb"] = (close - frame["bb_middle"]) / close.replace(0, np.nan)

    if "Volume" in frame.columns:
        frame["volume_sma_20"] = sma(frame["Volume"], 20)
        frame["volume_ratio"] = frame["Volume"] / frame["volume_sma_20"].replace(0, np.nan)
    else:
        frame["volume_sma_20"] = np.nan
        frame["volume_ratio"] = np.nan

    return frame
