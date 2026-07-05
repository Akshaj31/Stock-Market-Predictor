from __future__ import annotations

import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD


def compute_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    return RSIIndicator(series, window=window).rsi()


def compute_macd(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    macd = MACD(series)
    return (
        macd.macd(),
        macd.macd_signal(),
        macd.macd_diff(),
    )


def compute_returns(series: pd.Series, periods: int = 1) -> pd.Series:
    return series.pct_change(periods=periods) * 100
