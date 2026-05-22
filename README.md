# XAUUSD M15 Markov Strategy Backtester

Python backtesting project for an XAUUSD M15 scalping strategy using a 5-state Markov Chain as a regime filter and EMA/RSI as entry confirmation.

Phase 1 is backtesting only. The project does not place live orders.

## Strategy

- Asset: `XAUUSD`
- Platform data source: MetaTrader 5 historical candles
- Timeframe: `M15`
- Risk: 1% per trade
- Regime model: 5-state Markov Chain
- Entry confirmation: EMA 20, EMA 50, RSI 14
- Stop loss: `1.2 * ATR`
- Take profit: `1.5R`
- Max daily loss: 3%
- Max open trade: 1
- Spread filter: `spread <= 20% of ATR`

## Market States

1. `BULL_LOW_VOL`
2. `BULL_HIGH_VOL`
3. `BEAR_LOW_VOL`
4. `BEAR_HIGH_VOL`
5. `SIDEWAYS`

## Project Structure

```text
config.py
data/mt5_connector.py
indicators.py
state_classifier.py
markov_model.py
strategy.py
risk_manager.py
backtester.py
report.py
main.py
requirements.txt
README.md
```

## Setup

Install Python dependencies:

```bash
pip install -r requirements.txt
```

MetaTrader 5 must be installed and logged in on the same machine when fetching data directly from MT5.

## Run With MetaTrader 5 Data

```bash
python main.py
```

The connector fetches the latest `10000` candles for `XAUUSD` on `M15`.

## Run With CSV Data

You can also backtest from a CSV with at least:

```text
time,open,high,low,close,spread
```

Run:

```bash
python main.py --csv path/to/xauusd_m15.csv
```

If your CSV has no `spread` column, provide a default spread value:

```bash
python main.py --csv path/to/xauusd_m15.csv --spread-default 0.20
```

## Outputs

Backtest output is written to:

```text
reports/trade_logs.csv
reports/equity_curve.csv
```

The terminal prints:

- Final balance
- Return
- Win rate
- Profit factor
- Max drawdown
- Avg R
- Trades by direction
- Trades by state

## Notes

The backtester uses conservative intrabar logic: when both stop loss and take profit are inside the same candle, stop loss is assumed to hit first.

Position sizing uses:

```text
risk amount = balance * 1%
lots = risk amount / (stop distance * contract size)
```

For XAUUSD, the default contract size is set to `100`. Adjust `contract_size`, lot limits, commission, and slippage in `config.py` to match your broker.
