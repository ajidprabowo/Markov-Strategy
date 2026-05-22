from __future__ import annotations

import numpy as np
import pandas as pd

from config import StrategyConfig


def max_drawdown(equity: pd.Series) -> float:
    if equity.empty:
        return 0.0
    peak = equity.cummax()
    drawdown = (equity - peak) / peak
    return float(drawdown.min())


def build_metrics(
    trades: pd.DataFrame,
    equity: pd.DataFrame,
    config: StrategyConfig,
) -> dict:
    final_balance = (
        float(equity["balance"].iloc[-1])
        if not equity.empty and "balance" in equity
        else config.initial_balance
    )
    total_return = (final_balance - config.initial_balance) / config.initial_balance

    if trades.empty:
        return {
            "final_balance": final_balance,
            "return_pct": total_return * 100,
            "win_rate_pct": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": max_drawdown(equity.get("equity", pd.Series(dtype=float))) * 100,
            "avg_r": 0.0,
            "total_trades": 0,
            "trades_by_direction": {},
            "trades_by_state": {},
        }

    wins = trades[trades["pnl"] > 0]
    losses = trades[trades["pnl"] < 0]
    gross_profit = wins["pnl"].sum()
    gross_loss = abs(losses["pnl"].sum())
    profit_factor = np.inf if gross_loss == 0 and gross_profit > 0 else gross_profit / gross_loss if gross_loss else 0.0

    return {
        "final_balance": final_balance,
        "return_pct": total_return * 100,
        "win_rate_pct": (len(wins) / len(trades)) * 100,
        "profit_factor": float(profit_factor),
        "max_drawdown_pct": max_drawdown(equity["equity"]) * 100 if not equity.empty else 0.0,
        "avg_r": float(trades["r_multiple"].mean()),
        "total_trades": int(len(trades)),
        "trades_by_direction": trades["direction"].value_counts().to_dict(),
        "trades_by_state": trades["state"].value_counts().to_dict(),
    }


def print_metrics(metrics: dict) -> None:
    print("\nBacktest Metrics")
    print("----------------")
    print(f"Final balance: {metrics['final_balance']:.2f}")
    print(f"Return: {metrics['return_pct']:.2f}%")
    print(f"Win rate: {metrics['win_rate_pct']:.2f}%")
    print(f"Profit factor: {metrics['profit_factor']:.2f}")
    print(f"Max drawdown: {metrics['max_drawdown_pct']:.2f}%")
    print(f"Avg R: {metrics['avg_r']:.2f}")
    print(f"Total trades: {metrics['total_trades']}")
    print(f"Trades by direction: {metrics['trades_by_direction']}")
    print(f"Trades by state: {metrics['trades_by_state']}")
