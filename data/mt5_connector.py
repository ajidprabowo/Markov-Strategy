from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import pandas as pd

try:
    import MetaTrader5 as mt5
except ImportError:  # pragma: no cover - handled at runtime for users without MT5.
    mt5 = None


TIMEFRAME_MAP = {
    "M1": "TIMEFRAME_M1",
    "M5": "TIMEFRAME_M5",
    "M15": "TIMEFRAME_M15",
    "M30": "TIMEFRAME_M30",
    "H1": "TIMEFRAME_H1",
    "H4": "TIMEFRAME_H4",
    "D1": "TIMEFRAME_D1",
}


@dataclass
class MT5Connector:
    symbol: str
    timeframe: str
    candles_to_fetch: int
    logger: logging.Logger = logging.getLogger(__name__)

    def initialize(self) -> None:
        if mt5 is None:
            raise ImportError(
                "MetaTrader5 package is not installed. Install requirements and run on a machine with MT5."
            )

        if not mt5.initialize():
            code, message = mt5.last_error()
            raise ConnectionError(f"MT5 initialize failed: {code} {message}")

        symbol_info = mt5.symbol_info(self.symbol)
        if symbol_info is None:
            mt5.shutdown()
            raise ValueError(f"Symbol {self.symbol} not found in MetaTrader 5.")

        if not symbol_info.visible and not mt5.symbol_select(self.symbol, True):
            mt5.shutdown()
            raise ValueError(f"Symbol {self.symbol} is not visible and could not be selected.")

    def shutdown(self) -> None:
        if mt5 is not None:
            mt5.shutdown()

    def _timeframe_value(self) -> int:
        if mt5 is None:
            raise ImportError("MetaTrader5 package is not installed.")

        attr = TIMEFRAME_MAP.get(self.timeframe.upper())
        if attr is None:
            supported = ", ".join(sorted(TIMEFRAME_MAP))
            raise ValueError(f"Unsupported timeframe {self.timeframe}. Supported: {supported}")

        return getattr(mt5, attr)

    def fetch_rates(self) -> pd.DataFrame:
        self.initialize()
        try:
            rates = mt5.copy_rates_from_pos(
                self.symbol,
                self._timeframe_value(),
                0,
                self.candles_to_fetch,
            )
            if rates is None or len(rates) == 0:
                code, message = mt5.last_error()
                raise RuntimeError(f"No rates returned from MT5: {code} {message}")

            df = pd.DataFrame(rates)
            df["time"] = pd.to_datetime(df["time"], unit="s")
            df = df.rename(columns={"tick_volume": "volume"})
            expected = {"time", "open", "high", "low", "close", "spread"}
            missing = expected.difference(df.columns)
            if missing:
                raise RuntimeError(f"MT5 data missing required columns: {sorted(missing)}")

            df = df.sort_values("time").reset_index(drop=True)
            return df
        finally:
            self.shutdown()


def load_csv(path: str, spread_default: Optional[float] = None) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "time" not in df.columns:
        raise ValueError("CSV must contain a 'time' column.")

    df["time"] = pd.to_datetime(df["time"])
    required = {"open", "high", "low", "close"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"CSV missing required OHLC columns: {sorted(missing)}")

    if "spread" not in df.columns:
        if spread_default is None:
            raise ValueError("CSV must contain 'spread' or provide spread_default.")
        df["spread"] = spread_default

    if "volume" not in df.columns:
        df["volume"] = 0

    return df.sort_values("time").reset_index(drop=True)
