from pydantic import BaseModel, Field


class TrackedStockRead(BaseModel):
    ticker: str = Field(..., description="Tracked stock symbol")
    active: bool = Field(..., description="Whether the stock is currently tracked")
    notes: str | None = Field(None, description="Optional tracking notes")

    model_config = {"extra": "forbid"}
