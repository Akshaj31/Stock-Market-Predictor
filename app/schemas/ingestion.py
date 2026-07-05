from pydantic import BaseModel, Field


class IngestionResult(BaseModel):
    ticker: str = Field(..., description="Ingested stock symbol")
    period: str = Field(..., description="Provider period requested")
    source: str = Field(..., description="Market data source")
    company_created: bool = Field(..., description="Whether a new company record was created")
    rows_fetched: int = Field(..., description="Number of historical rows fetched from the provider")
    prices_inserted: int = Field(..., description="Number of new historical price rows inserted")
    prices_skipped: int = Field(..., description="Number of historical price rows already present")
    start_date: str | None = Field(None, description="Earliest historical date fetched")
    end_date: str | None = Field(None, description="Latest historical date fetched")
    error: str | None = Field(None, description="Error message if ingestion failed")

    model_config = {"extra": "forbid"}
