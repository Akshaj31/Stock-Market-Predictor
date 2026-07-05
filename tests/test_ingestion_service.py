from typing import Any, Iterable

import pytest

from app.exceptions import ProviderError
from app.providers.base import MarketDataProvider
from app.repositories.market_data_repository import (
    CompanyUpsertResult,
    FeatureUpsertResult,
    MarketDataRepository,
    PriceUpsertResult,
)
from app.schemas.backtest import ForwardReturn
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote
from app.schemas.tracked_stock import TrackedStockRead
from app.services.ingestion_service import MarketDataIngestionService


class FakeCompany:
    id = 1
    ticker = "AAPL"


class FakeProvider(MarketDataProvider):
    def __init__(self, should_fail_history: bool = False) -> None:
        self.should_fail_history = should_fail_history

    def get_quote(self, ticker: str) -> dict[str, Any]:
        return {
            "ticker": ticker.upper(),
            "company_name": "Apple Inc.",
            "current_price": 210.0,
            "previous_close": 209.0,
            "day_high": 212.0,
            "day_low": 208.0,
            "volume": 1000000,
            "market_cap": 3000000000000,
            "sector": "Technology",
            "industry": "Consumer Electronics",
            "exchange": "NMS",
            "currency": "USD",
            "timestamp": "2026-07-02T00:00:00+00:00",
        }

    def get_history(self, ticker: str, period: str) -> list[dict[str, Any]]:
        if self.should_fail_history:
            raise ProviderError("Provider unavailable")

        return [
            {
                "date": "2026-07-01",
                "open": 200.0,
                "high": 212.0,
                "low": 198.0,
                "close": 210.0,
                "volume": 1000000,
            }
        ]

    def get_fundamentals(self, ticker: str) -> dict[str, Any]:
        return {
            "ticker": ticker,
            "as_of_date": "2026-07-01",
            "pe_ratio": None,
            "pb_ratio": None,
            "dividend_yield": None,
            "roe": None,
            "roa": None,
            "debt_to_equity": None,
            "current_ratio": None,
            "quick_ratio": None,
            "profit_margin": None,
            "gross_margin": None,
            "revenue_per_share": None,
            "book_value_per_share": None,
            "earnings_per_share": None,
            "forward_eps": None,
            "peg_ratio": None,
            "beta": None,
        }


class FakeRepository(MarketDataRepository):
    def __init__(self) -> None:
        self.company_quote: StockQuote | None = None
        self.prices: list[HistoricalQuote] = []
        self.source: str | None = None
        self.committed = False
        self.rolled_back = False

    def upsert_company(self, quote: StockQuote) -> CompanyUpsertResult:
        self.company_quote = quote
        return CompanyUpsertResult(company=FakeCompany(), created=True)

    def upsert_prices(
        self,
        company: FakeCompany,
        prices: Iterable[HistoricalQuote],
        source: str = "yahoo",
    ) -> PriceUpsertResult:
        self.prices = list(prices)
        self.source = source
        return PriceUpsertResult(
            inserted=len(self.prices),
            skipped=0,
            start_date=self.prices[0].date if self.prices else None,
            end_date=self.prices[-1].date if self.prices else None,
        )

    def get_history(self, ticker: str, source: str = "yahoo") -> list[HistoricalQuote]:
        return self.prices

    def get_history_until(self, ticker: str, as_of_date, source: str = "yahoo") -> list[HistoricalQuote]:
        return self.prices

    def get_company_by_ticker(self, ticker: str):
        return FakeCompany()

    def get_existing_feature_dates(self, company, source: str = "yahoo") -> set:
        return set()

    def upsert_fundamentals(self, company, fundamentals: dict[str, Any]) -> None:
        pass

    def upsert_stock_features(
        self,
        company,
        features,
        source: str = "yahoo",
    ) -> FeatureUpsertResult:
        return FeatureUpsertResult(inserted=0, skipped=0, start_date=None, end_date=None)

    def get_forward_return(
        self,
        ticker: str,
        as_of_date,
        horizon_days: int,
        source: str = "yahoo",
    ) -> ForwardReturn | None:
        return None

    def track_stock(self, ticker: str, notes: str | None = None) -> TrackedStockRead:
        return TrackedStockRead(ticker=ticker.upper(), active=True, notes=notes)

    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        return []

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True


def test_ingest_ticker_history_fetches_and_persists_market_data() -> None:
    repository = FakeRepository()
    service = MarketDataIngestionService(FakeProvider(), repository)

    result = service.ingest_ticker_history("aapl", period="1y")

    assert result.ticker == "AAPL"
    assert result.period == "1y"
    assert result.source == "yahoo"
    assert result.company_created is True
    assert result.rows_fetched == 1
    assert result.prices_inserted == 1
    assert result.prices_skipped == 0
    assert result.start_date == "2026-07-01"
    assert result.end_date == "2026-07-01"
    assert repository.company_quote is not None
    assert repository.company_quote.ticker == "AAPL"
    assert repository.source == "yahoo"
    assert repository.committed is True
    assert repository.rolled_back is False


def test_ingest_ticker_history_rolls_back_when_provider_fails() -> None:
    repository = FakeRepository()
    service = MarketDataIngestionService(FakeProvider(should_fail_history=True), repository)

    with pytest.raises(ProviderError):
        service.ingest_ticker_history("aapl")

    assert repository.committed is False
    assert repository.rolled_back is True
