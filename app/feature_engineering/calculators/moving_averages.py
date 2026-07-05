from __future__ import annotations

import pandas as pd
from ta.trend import EMAIndicator, SMAIndicator


def compute_sma(series: pd.Series, window: int) -> pd.Series:
    return SMAIndicator(series, window=window).sma_indicator()


def compute_ema(series: pd.Series, window: int) -> pd.Series:
    return EMAIndicator(series, window=window).ema_indicator()
