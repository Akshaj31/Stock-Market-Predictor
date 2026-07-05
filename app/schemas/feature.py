from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class FeatureGenerationResult(BaseModel):
    ticker: str = Field(..., description="Stock symbol for which features were generated")
    features_generated: int = Field(..., description="Number of feature rows inserted")
    features_skipped: int = Field(..., description="Number of feature rows already present")
    processing_time_ms: int = Field(..., description="Elapsed time in milliseconds")
    error: str | None = Field(None, description="Error message if generation failed")

    model_config = {"extra": "forbid"}


class StockFeatureRead(BaseModel):
    date: str = Field(..., description="Feature date in ISO format")
    source: str = Field(..., description="Data source (e.g., 'yahoo')")
    daily_return: float | None = Field(None, description="Daily return")
    weekly_return: float | None = Field(None, description="Weekly return")
    monthly_return: float | None = Field(None, description="Monthly return")
    sma20: float | None = Field(None, description="20-day simple moving average")
    sma50: float | None = Field(None, description="50-day simple moving average")
    sma100: float | None = Field(None, description="100-day simple moving average")
    sma200: float | None = Field(None, description="200-day simple moving average")
    ema20: float | None = Field(None, description="20-day exponential moving average")
    ema50: float | None = Field(None, description="50-day exponential moving average")
    rsi14: float | None = Field(None, description="14-day relative strength index")
    macd: float | None = Field(None, description="MACD value")
    macd_signal: float | None = Field(None, description="MACD signal line")
    macd_histogram: float | None = Field(None, description="MACD histogram")
    bollinger_upper: float | None = Field(None, description="Bollinger band upper bound")
    bollinger_lower: float | None = Field(None, description="Bollinger band lower bound")
    atr14: float | None = Field(None, description="14-day average true range")
    volatility20: float | None = Field(None, description="20-day volatility")
    price_vs_52w_high: float | None = Field(None, description="Price vs 52-week high")
    volume_ma20: float | None = Field(None, description="20-day volume moving average")
    volume_change: float | None = Field(None, description="Volume change")
