from pydantic import BaseModel, Field
from typing import Any, Dict, Optional
from datetime import datetime


class ForwardReturn(BaseModel):
    ticker: str = Field(..., description="Stock symbol")
    as_of_date: str = Field(..., description="Point-in-time evaluation date")
    horizon_days: int = Field(..., description="Forward evaluation horizon in calendar days")
    start_date: str = Field(..., description="Trading date used as the starting price")
    end_date: str = Field(..., description="Trading date used as the ending price")
    start_price: float = Field(..., description="Starting close price")
    end_price: float = Field(..., description="Ending close price")
    return_pct: float = Field(..., description="Forward return as a percentage")

    model_config = {"extra": "forbid"}


class StrategyConfig(BaseModel):
    type: str = Field(..., description="Strategy type identifier, e.g. 'rsi' or 'sma_crossover'")
    params: Dict[str, Any] = Field(default_factory=dict, description="Strategy-specific parameters")

    model_config = {"extra": "forbid"}


class BacktestRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker to run backtest on")
    strategy: StrategyConfig = Field(..., description="Strategy configuration produced by LLM or UI")
    start_date: Optional[str] = Field(None, description="Optional ISO start date for backtest")
    end_date: Optional[str] = Field(None, description="Optional ISO end date for backtest")
    initial_cash: float = Field(10000.0, description="Initial capital for backtest")
    fee_per_trade: float = Field(0.0, description="Fixed fee per trade in currency units")
    slippage_pct: float = Field(0.0, description="Slippage as fraction of price (e.g., 0.001 = 0.1%)")

    model_config = {"extra": "forbid"}


class BacktestSummary(BaseModel):
    total_return_pct: float
    max_drawdown_pct: float
    sharpe: Optional[float]
    trades: int

    model_config = {"extra": "forbid"}


# Research Schemas
class NewsArticleCreate(BaseModel):
    ticker: Optional[str] = Field(None, description="Stock ticker (optional)")
    title: str = Field(..., description="Article title")
    summary: Optional[str] = Field(None, description="Article summary")
    source: str = Field(..., description="News source")
    url: Optional[str] = Field(None, description="Article URL")
    published_at: Optional[datetime] = Field(None, description="Publication timestamp")
    raw_content: Optional[str] = Field(None, description="Full article text")

    model_config = {"extra": "forbid"}


class NewsAnalysisRead(BaseModel):
    id: int
    article_id: int
    summary: Optional[str]
    bullish_points: Optional[str]
    bearish_points: Optional[str]
    companies_affected: Optional[str]
    confidence: Optional[float]
    topics: Optional[str]
    generated_at: datetime

    model_config = {"extra": "forbid"}


class ResearchNoteCreate(BaseModel):
    ticker: str = Field(..., description="Stock ticker")
    summary: Optional[str] = Field(None, description="Summary of research")
    positive_points: Optional[str] = Field(None, description="Bullish observations")
    negative_points: Optional[str] = Field(None, description="Bearish observations")
    observations: Optional[str] = Field(None, description="Interesting observations")
    confidence: Optional[float] = Field(None, ge=0, le=100, description="Confidence 0-100")
    news_dates_included: Optional[str] = Field(None, description="Date range of news considered")

    model_config = {"extra": "forbid"}


class ResearchNoteRead(BaseModel):
    id: int
    ticker: str
    summary: Optional[str]
    positive_points: Optional[str]
    negative_points: Optional[str]
    observations: Optional[str]
    confidence: Optional[float]
    news_dates_included: Optional[str]
    generated_at: datetime

    model_config = {"extra": "forbid"}
