from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from config import StrategyConfig


@dataclass(frozen=True)
class Signal:
    direction: str
    reason: str


def _spread_ok(row: pd.Series, config: StrategyConfig) -> bool:
    atr_value = row.get("atr")
    spread = row.get("spread_price")
    if pd.isna(atr_value) or pd.isna(spread) or atr_value <= 0:
        return False
    return spread <= config.spread_atr_max_ratio * atr_value


def generate_signal(row: pd.Series, config: StrategyConfig) -> Optional[Signal]:
    required = [
        "close",
        "ema_fast",
        "ema_trend",
        "rsi",
        "atr",
        "markov_bull_prob",
        "markov_bear_prob",
        "markov_sideways_prob",
    ]
    if any(pd.isna(row.get(column)) for column in required):
        return None

    if not _spread_ok(row, config):
        return None

    sideways_ok = row["markov_sideways_prob"] <= config.sideways_probability_max
    if not sideways_ok:
        return None

    buy_ok = (
        row["markov_bull_prob"] >= config.bull_probability_threshold
        and row["close"] > row["ema_trend"]
        and row["ema_fast"] > row["ema_trend"]
        and config.buy_rsi_min <= row["rsi"] <= config.buy_rsi_max
    )
    if buy_ok:
        return Signal(direction="BUY", reason="markov_bull_ema_rsi")

    sell_ok = (
        row["markov_bear_prob"] >= config.bear_probability_threshold
        and row["close"] < row["ema_trend"]
        and row["ema_fast"] < row["ema_trend"]
        and config.sell_rsi_min <= row["rsi"] <= config.sell_rsi_max
    )
    if sell_ok:
        return Signal(direction="SELL", reason="markov_bear_ema_rsi")

    return None
