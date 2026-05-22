from __future__ import annotations

from enum import Enum

import numpy as np
import pandas as pd

from config import StrategyConfig


class MarketState(str, Enum):
    BULL_LOW_VOL = "BULL_LOW_VOL"
    BULL_HIGH_VOL = "BULL_HIGH_VOL"
    BEAR_LOW_VOL = "BEAR_LOW_VOL"
    BEAR_HIGH_VOL = "BEAR_HIGH_VOL"
    SIDEWAYS = "SIDEWAYS"


BULL_STATES = {MarketState.BULL_LOW_VOL.value, MarketState.BULL_HIGH_VOL.value}
BEAR_STATES = {MarketState.BEAR_LOW_VOL.value, MarketState.BEAR_HIGH_VOL.value}


def classify_state(row: pd.Series, config: StrategyConfig) -> str:
    ret = row.get("returns", np.nan)
    atr_value = row.get("atr", np.nan)
    atr_ma = row.get("atr_ma", np.nan)

    if pd.isna(ret) or pd.isna(atr_value) or pd.isna(atr_ma) or atr_ma <= 0:
        return MarketState.SIDEWAYS.value

    high_vol = atr_value > atr_ma

    if ret > config.return_threshold:
        return MarketState.BULL_HIGH_VOL.value if high_vol else MarketState.BULL_LOW_VOL.value

    if ret < -config.return_threshold:
        return MarketState.BEAR_HIGH_VOL.value if high_vol else MarketState.BEAR_LOW_VOL.value

    return MarketState.SIDEWAYS.value


def add_states(df: pd.DataFrame, config: StrategyConfig) -> pd.DataFrame:
    data = df.copy()
    data["state"] = data.apply(lambda row: classify_state(row, config), axis=1)
    return data
