from __future__ import annotations

from datetime import date
from typing import Any, Iterable

import pandas as pd

from app.feature_engineering.calculators.moving_averages import compute_ema, compute_sma
from app.feature_engineering.calculators.momentum import compute_macd, compute_rsi, compute_returns
from app.feature_engineering.calculators.volume import compute_volume_change, compute_volume_ma
from app.feature_engineering.calculators.volatility import compute_atr, compute_bollinger_bands, compute_volatility
from app.schemas.history import HistoricalQuote


def build_price_dataframe(history: Iterable[HistoricalQuote]) -> pd.DataFrame:
    df = pd.DataFrame([row.model_dump() for row in history])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df = df.set_index("date").sort_index()
    return df


def compute_feature_frame(history: Iterable[HistoricalQuote]) -> pd.DataFrame:
    df = build_price_dataframe(history)
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    df["daily_return"] = compute_returns(close, periods=1)
    df["weekly_return"] = compute_returns(close, periods=5)
    df["monthly_return"] = compute_returns(close, periods=21)

    df["sma20"] = compute_sma(close, window=20)
    df["sma50"] = compute_sma(close, window=50)
    df["sma100"] = compute_sma(close, window=100)
    df["sma200"] = compute_sma(close, window=200)

    df["ema20"] = compute_ema(close, window=20)
    df["ema50"] = compute_ema(close, window=50)

    df["rsi14"] = compute_rsi(close, window=14)

    macd_line, macd_signal, macd_histogram = compute_macd(close)
    df["macd"] = macd_line
    df["macd_signal"] = macd_signal
    df["macd_histogram"] = macd_histogram

    df["bollinger_upper"], df["bollinger_lower"] = compute_bollinger_bands(close)
    df["atr14"] = compute_atr(high, low, close, window=14)
    df["volatility20"] = compute_volatility(close, window=20)

    df["price_vs_52w_high"] = close / close.rolling(window=252, min_periods=1).max()

    df["volume_ma20"] = compute_volume_ma(volume, window=20)
    df["volume_change"] = compute_volume_change(volume)

    return df


def to_feature_rows(feature_frame: pd.DataFrame) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for date_index, row in feature_frame.iterrows():
        rows.append(
            {
                "date": date_index.isoformat(),
                "daily_return": _to_optional_float(row.get("daily_return")),
                "weekly_return": _to_optional_float(row.get("weekly_return")),
                "monthly_return": _to_optional_float(row.get("monthly_return")),
                "sma20": _to_optional_float(row.get("sma20")),
                "sma50": _to_optional_float(row.get("sma50")),
                "sma100": _to_optional_float(row.get("sma100")),
                "sma200": _to_optional_float(row.get("sma200")),
                "ema20": _to_optional_float(row.get("ema20")),
                "ema50": _to_optional_float(row.get("ema50")),
                "rsi14": _to_optional_float(row.get("rsi14")),
                "macd": _to_optional_float(row.get("macd")),
                "macd_signal": _to_optional_float(row.get("macd_signal")),
                "macd_histogram": _to_optional_float(row.get("macd_histogram")),
                "bollinger_upper": _to_optional_float(row.get("bollinger_upper")),
                "bollinger_lower": _to_optional_float(row.get("bollinger_lower")),
                "atr14": _to_optional_float(row.get("atr14")),
                "volatility20": _to_optional_float(row.get("volatility20")),
                "price_vs_52w_high": _to_optional_float(row.get("price_vs_52w_high")),
                "volume_ma20": _to_optional_float(row.get("volume_ma20")),
                "volume_change": _to_optional_float(row.get("volume_change")),
            }
        )
    return rows


def _to_optional_float(value: object | None) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)
