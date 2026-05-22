from __future__ import annotations

import argparse
import logging

from backtester import Backtester, save_backtest_outputs
from config import CONFIG
from data.mt5_connector import MT5Connector, load_csv
from indicators import add_indicators
from markov_model import add_markov_probabilities
from report import build_metrics, print_metrics
from state_classifier import add_states


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="XAUUSD M15 Markov regime backtester.")
    parser.add_argument(
        "--csv",
        help="Optional OHLC CSV input. If omitted, data is fetched from MetaTrader 5.",
    )
    parser.add_argument(
        "--spread-default",
        type=float,
        default=None,
        help="Default spread price value when CSV has no spread column.",
    )
    return parser.parse_args()


def prepare_data(args: argparse.Namespace):
    if args.csv:
        raw = load_csv(args.csv, spread_default=args.spread_default)
    else:
        connector = MT5Connector(
            symbol=CONFIG.symbol,
            timeframe=CONFIG.timeframe,
            candles_to_fetch=CONFIG.candles_to_fetch,
        )
        raw = connector.fetch_rates()

    data = add_indicators(raw, CONFIG)
    data = add_states(data, CONFIG)
    data = add_markov_probabilities(data, CONFIG)
    return data


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )

    try:
        args = parse_args()
        data = prepare_data(args)
        backtester = Backtester(data, CONFIG)
        trades, equity = backtester.run()
        trades_path, equity_path = save_backtest_outputs(trades, equity, CONFIG)
        metrics = build_metrics(trades, equity, CONFIG)
        print_metrics(metrics)
        print(f"\nSaved trade logs: {trades_path}")
        print(f"Saved equity curve: {equity_path}")
    except Exception as exc:
        logging.exception("Backtest failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
