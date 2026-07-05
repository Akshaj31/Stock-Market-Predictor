from pydantic import BaseModel, Field


class StockQuote(BaseModel):
    ticker: str = Field(..., description="Stock symbol")
    company_name: str = Field(..., description="Registered company name")
    current_price: float = Field(..., description="Latest market price")
    previous_close: float | None = Field(None, description="Previous trading session close price")
    day_high: float | None = Field(None, description="Highest price for the current trading day")
    day_low: float | None = Field(None, description="Lowest price for the current trading day")
    volume: int | None = Field(None, description="Trading volume for the current session")
    market_cap: int | None = Field(None, description="Market capitalization")
    sector: str | None = Field(None, description="Company sector")
    industry: str | None = Field(None, description="Company industry")
    exchange: str | None = Field(None, description="Primary exchange")
    currency: str | None = Field(None, description="Quote currency")
    timestamp: str = Field(..., description="ISO 8601 timestamp for the quote")

    model_config = {"extra": "forbid"}
