from __future__ import annotations

import math
from dataclasses import dataclass

from config import StrategyConfig


@dataclass
class RiskManager:
    config: StrategyConfig

    def position_size(self, balance: float, stop_distance: float) -> float:
        if balance <= 0 or stop_distance <= 0:
            return 0.0

        risk_amount = balance * self.config.risk_per_trade
        raw_lots = risk_amount / (stop_distance * self.config.contract_size)
        stepped = math.floor(raw_lots / self.config.lot_step) * self.config.lot_step
        lots = max(self.config.min_lot, min(stepped, self.config.max_lot))

        if lots * stop_distance * self.config.contract_size > risk_amount * 1.05:
            return 0.0

        return round(lots, 2)

    def daily_loss_limit_hit(self, current_balance: float, day_start_balance: float) -> bool:
        if day_start_balance <= 0:
            return True
        drawdown = (day_start_balance - current_balance) / day_start_balance
        return drawdown >= self.config.max_daily_loss

    def commission(self, lots: float) -> float:
        return lots * self.config.commission_per_lot_round_turn
