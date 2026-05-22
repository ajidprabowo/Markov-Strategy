from __future__ import annotations

import numpy as np
import pandas as pd

from config import StrategyConfig


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    value = 100 - (100 / (1 + rs))
    return value.fillna(50.0)


def atr(df: pd.DataFrame, period: int) -> pd.Series:
    previous_close = df["close"].shift(1)
    true_range = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - previous_close).abs(),
            (df["low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def add_indicators(df: pd.DataFrame, config: StrategyConfig) -> pd.DataFrame:
    data = df.copy()
    data["returns"] = data["close"].pct_change()
    data["ema_fast"] = ema(data["close"], config.ema_fast)
    data["ema_trend"] = ema(data["close"], config.ema_trend)
    data["rsi"] = rsi(data["close"], config.rsi_period)
    data["atr"] = atr(data, config.atr_period)
    data["atr_ma"] = data["atr"].rolling(config.atr_ma_period, min_periods=config.atr_ma_period).mean()
    data["spread_price"] = data["spread"].astype(float)
    return data
