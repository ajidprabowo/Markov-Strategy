from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from config import StrategyConfig
from risk_manager import RiskManager
from strategy import Signal, generate_signal


@dataclass
class Position:
    direction: str
    entry_time: pd.Timestamp
    entry_price: float
    stop_loss: float
    take_profit: float
    lots: float
    risk_amount: float
    state: str
    signal_reason: str


@dataclass
class Trade:
    direction: str
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    stop_loss: float
    take_profit: float
    lots: float
    pnl: float
    r_multiple: float
    exit_reason: str
    state: str
    signal_reason: str
    balance_after: float


class Backtester:
    def __init__(self, data: pd.DataFrame, config: StrategyConfig):
        self.data = data.reset_index(drop=True)
        self.config = config
        self.risk = RiskManager(config)
        self.balance = config.initial_balance
        self.trades: list[Trade] = []
        self.equity_curve: list[dict] = []
        self.position: Optional[Position] = None
        self.day_start_balance = config.initial_balance
        self.current_day = None

    def _entry_price(self, row: pd.Series, signal: Signal) -> float:
        spread = float(row.get("spread_price", 0.0))
        slippage = float(self.config.slippage_points)
        if signal.direction == "BUY":
            return float(row["close"]) + spread + slippage
        return float(row["close"]) - spread - slippage

    def _open_position(self, row: pd.Series, signal: Signal) -> None:
        atr_value = float(row["atr"])
        stop_distance = self.config.stop_loss_atr_multiplier * atr_value
        lots = self.risk.position_size(self.balance, stop_distance)
        if lots <= 0:
            return

        entry = self._entry_price(row, signal)
        risk_amount = stop_distance * self.config.contract_size * lots

        if signal.direction == "BUY":
            stop_loss = entry - stop_distance
            take_profit = entry + (self.config.take_profit_r * stop_distance)
        else:
            stop_loss = entry + stop_distance
            take_profit = entry - (self.config.take_profit_r * stop_distance)

        self.position = Position(
            direction=signal.direction,
            entry_time=row["time"],
            entry_price=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            lots=lots,
            risk_amount=risk_amount,
            state=str(row["state"]),
            signal_reason=signal.reason,
        )

    def _exit_position(self, row: pd.Series, exit_price: float, exit_reason: str) -> None:
        if self.position is None:
            return

        pos = self.position
        if pos.direction == "BUY":
            gross_pnl = (exit_price - pos.entry_price) * self.config.contract_size * pos.lots
        else:
            gross_pnl = (pos.entry_price - exit_price) * self.config.contract_size * pos.lots

        pnl = gross_pnl - self.risk.commission(pos.lots)
        self.balance += pnl
        r_multiple = pnl / pos.risk_amount if pos.risk_amount else 0.0

        self.trades.append(
            Trade(
                direction=pos.direction,
                entry_time=pos.entry_time,
                exit_time=row["time"],
                entry_price=pos.entry_price,
                exit_price=exit_price,
                stop_loss=pos.stop_loss,
                take_profit=pos.take_profit,
                lots=pos.lots,
                pnl=pnl,
                r_multiple=r_multiple,
                exit_reason=exit_reason,
                state=pos.state,
                signal_reason=pos.signal_reason,
                balance_after=self.balance,
            )
        )
        self.position = None

    def _check_exit(self, row: pd.Series) -> None:
        if self.position is None:
            return

        pos = self.position
        high = float(row["high"])
        low = float(row["low"])

        if pos.direction == "BUY":
            stop_hit = low <= pos.stop_loss
            target_hit = high >= pos.take_profit
            if stop_hit:
                self._exit_position(row, pos.stop_loss, "stop_loss")
            elif target_hit:
                self._exit_position(row, pos.take_profit, "take_profit")
        else:
            stop_hit = high >= pos.stop_loss
            target_hit = low <= pos.take_profit
            if stop_hit:
                self._exit_position(row, pos.stop_loss, "stop_loss")
            elif target_hit:
                self._exit_position(row, pos.take_profit, "take_profit")

    def _mark_equity(self, row: pd.Series) -> None:
        floating = 0.0
        if self.position is not None:
            pos = self.position
            close = float(row["close"])
            if pos.direction == "BUY":
                floating = (close - pos.entry_price) * self.config.contract_size * pos.lots
            else:
                floating = (pos.entry_price - close) * self.config.contract_size * pos.lots

        self.equity_curve.append(
            {
                "time": row["time"],
                "balance": self.balance,
                "equity": self.balance + floating,
                "open_position": self.position.direction if self.position else "",
            }
        )

    def _roll_day(self, row: pd.Series) -> None:
        day = row["time"].date()
        if self.current_day != day:
            self.current_day = day
            self.day_start_balance = self.balance

    def run(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        min_start = max(
            self.config.markov_window,
            self.config.atr_period,
            self.config.atr_ma_period,
            self.config.ema_trend,
            self.config.rsi_period,
        )

        for idx in range(min_start, len(self.data)):
            row = self.data.iloc[idx]
            self._roll_day(row)
            self._check_exit(row)

            can_trade = (
                self.position is None
                and not self.risk.daily_loss_limit_hit(self.balance, self.day_start_balance)
                and self.config.max_open_trades >= 1
            )
            if can_trade:
                signal = generate_signal(row, self.config)
                if signal:
                    self._open_position(row, signal)

            self._mark_equity(row)

        if self.position is not None and len(self.data) > 0:
            self._exit_position(self.data.iloc[-1], float(self.data.iloc[-1]["close"]), "end_of_data")

        trades_df = pd.DataFrame([asdict(trade) for trade in self.trades])
        equity_df = pd.DataFrame(self.equity_curve)
        return trades_df, equity_df


def save_backtest_outputs(
    trades: pd.DataFrame,
    equity: pd.DataFrame,
    config: StrategyConfig,
) -> tuple[Path, Path]:
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    trades_path = output_dir / "trade_logs.csv"
    equity_path = output_dir / "equity_curve.csv"
    trades.to_csv(trades_path, index=False)
    equity.to_csv(equity_path, index=False)
    return trades_path, equity_path
