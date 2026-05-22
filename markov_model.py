from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import pandas as pd

from config import StrategyConfig
from state_classifier import BEAR_STATES, BULL_STATES, MarketState


ALL_STATES = [state.value for state in MarketState]


@dataclass(frozen=True)
class MarkovProbabilities:
    bull: float
    bear: float
    sideways: float
    next_state_probs: dict[str, float]


def transition_probabilities(states: list[str], current_state: str) -> dict[str, float]:
    transitions = Counter()
    total = 0

    for idx in range(len(states) - 1):
        if states[idx] == current_state:
            transitions[states[idx + 1]] += 1
            total += 1

    if total == 0:
        return {state: 1.0 / len(ALL_STATES) for state in ALL_STATES}

    return {state: transitions[state] / total for state in ALL_STATES}


def estimate_next_state_probabilities(
    df: pd.DataFrame,
    index: int,
    config: StrategyConfig,
) -> MarkovProbabilities:
    start = max(0, index - config.markov_window)
    window = df.iloc[start : index + 1]["state"].dropna().astype(str).tolist()

    if len(window) < 2:
        uniform = {state: 1.0 / len(ALL_STATES) for state in ALL_STATES}
        return MarkovProbabilities(bull=0.4, bear=0.4, sideways=0.2, next_state_probs=uniform)

    current_state = window[-1]
    probs = transition_probabilities(window, current_state)
    bull = sum(probs[state] for state in BULL_STATES)
    bear = sum(probs[state] for state in BEAR_STATES)
    sideways = probs[MarketState.SIDEWAYS.value]

    return MarkovProbabilities(
        bull=bull,
        bear=bear,
        sideways=sideways,
        next_state_probs=probs,
    )


def add_markov_probabilities(df: pd.DataFrame, config: StrategyConfig) -> pd.DataFrame:
    data = df.copy()
    bull_probs = []
    bear_probs = []
    sideways_probs = []

    for idx in range(len(data)):
        probs = estimate_next_state_probabilities(data, idx, config)
        bull_probs.append(probs.bull)
        bear_probs.append(probs.bear)
        sideways_probs.append(probs.sideways)

    data["markov_bull_prob"] = bull_probs
    data["markov_bear_prob"] = bear_probs
    data["markov_sideways_prob"] = sideways_probs
    return data
