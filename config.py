from dataclasses import dataclass


@dataclass(frozen=True)
class StrategyConfig:
    symbol: str = "XAUUSD"
    timeframe: str = "M15"
    candles_to_fetch: int = 10000

    initial_balance: float = 10000.0
    risk_per_trade: float = 0.01
    max_daily_loss: float = 0.03
    max_open_trades: int = 1

    markov_window: int = 200
    return_threshold: float = 0.001

    atr_period: int = 14
    atr_ma_period: int = 50
    ema_fast: int = 20
    ema_trend: int = 50
    rsi_period: int = 14

    buy_rsi_min: float = 45.0
    buy_rsi_max: float = 70.0
    sell_rsi_min: float = 30.0
    sell_rsi_max: float = 55.0

    bull_probability_threshold: float = 0.56
    bear_probability_threshold: float = 0.56
    sideways_probability_max: float = 0.40

    stop_loss_atr_multiplier: float = 1.2
    take_profit_r: float = 1.5
    spread_atr_max_ratio: float = 0.20

    contract_size: float = 100.0
    min_lot: float = 0.01
    lot_step: float = 0.01
    max_lot: float = 100.0
    commission_per_lot_round_turn: float = 0.0
    slippage_points: float = 0.0

    output_dir: str = "reports"


CONFIG = StrategyConfig()
