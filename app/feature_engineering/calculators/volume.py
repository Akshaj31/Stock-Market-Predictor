from __future__ import annotations

import pandas as pd


def compute_volume_ma(series: pd.Series, window: int = 20) -> pd.Series:
    return series.rolling(window=window).mean()


def compute_volume_change(series: pd.Series) -> pd.Series:
    return series.pct_change() * 100
