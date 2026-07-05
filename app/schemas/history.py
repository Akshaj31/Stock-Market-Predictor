from pydantic import BaseModel, Field


class HistoricalQuote(BaseModel):
    date: str = Field(..., description="Date of the historical candle in ISO format")
    open: float = Field(..., description="Open price")
    high: float = Field(..., description="High price")
    low: float = Field(..., description="Low price")
    close: float = Field(..., description="Close price")
    volume: int = Field(..., description="Trading volume")

    model_config = {"extra": "forbid"}
