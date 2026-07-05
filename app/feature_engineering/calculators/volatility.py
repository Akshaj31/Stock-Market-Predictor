from __future__ import annotations

import pandas as pd
from ta.volatility import AverageTrueRange, BollingerBands


def compute_atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
    return AverageTrueRange(high, low, close, window=window).average_true_range()


def compute_bollinger_bands(close: pd.Series, window: int = 20, window_dev: int = 2) -> tuple[pd.Series, pd.Series]:
    bands = BollingerBands(close, window=window, window_dev=window_dev)
    return bands.bollinger_hband(), bands.bollinger_lband()


def compute_volatility(series: pd.Series, window: int = 20) -> pd.Series:
    return series.pct_change().rolling(window).std() * (252 ** 0.5) * 100
