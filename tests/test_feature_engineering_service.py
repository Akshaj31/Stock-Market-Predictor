from datetime import date, timedelta
from typing import Any, Iterable

from app.exceptions import InvalidTickerError
from app.feature_engineering.feature_service import FeatureEngineeringService
from app.models.market import Company
from app.repositories.market_data_repository import FeatureUpsertResult, MarketDataRepository
from app.schemas.history import HistoricalQuote
from app.schemas.tracked_stock import TrackedStockRead


class FakeFeatureRepository(MarketDataRepository):
    def __init__(self, existing_dates: set[date] | None = None, history: list[HistoricalQuote] | None = None) -> None:
        self.company = Company(id=1, ticker="AAPL", name="Apple Inc.")
        self.history = history or []
        self.existing_dates = existing_dates or set()
        self.feature_rows: list[dict[str, Any]] = []
        self.committed = False
        self.rolled_back = False

    def upsert_company(self, quote: Any) -> Any:
        raise NotImplementedError

    def upsert_prices(self, company: Company, prices: Iterable[HistoricalQuote], source: str = "yahoo") -> Any:
        raise NotImplementedError

    def upsert_fundamentals(self, company: Company, fundamentals: dict[str, Any]) -> Any:
        raise NotImplementedError

    def get_company_by_ticker(self, ticker: str) -> Company | None:
        return self.company if ticker == "AAPL" else None

    def get_existing_feature_dates(self, company: Company, source: str = "yahoo") -> set[date]:
        return self.existing_dates

    def upsert_stock_features(
        self,
        company: Company,
        features: Iterable[dict[str, Any]],
        source: str = "yahoo",
    ) -> FeatureUpsertResult:
        self.feature_rows = list(features)
        inserted = len([row for row in self.feature_rows if date.fromisoformat(row["date"]) not in self.existing_dates])
        skipped = len(self.feature_rows) - inserted
        return FeatureUpsertResult(
            inserted=inserted,
            skipped=skipped,
            start_date=self.feature_rows[0]["date"] if self.feature_rows else None,
            end_date=self.feature_rows[-1]["date"] if self.feature_rows else None,
        )

    def get_history(self, ticker: str, source: str = "yahoo") -> list[HistoricalQuote]:
        return self.history

    def get_history_until(self, ticker: str, as_of_date: date, source: str = "yahoo") -> list[HistoricalQuote]:
        raise NotImplementedError

    def get_forward_return(
        self,
        ticker: str,
        as_of_date: date,
        horizon_days: int,
        source: str = "yahoo",
    ) -> Any:
        raise NotImplementedError

    def track_stock(self, ticker: str, notes: str | None = None) -> Any:
        raise NotImplementedError

    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        return [TrackedStockRead(ticker="AAPL", active=True, notes="Test")]

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True


def make_history(days: int = 30) -> list[HistoricalQuote]:
    today = date(2026, 7, 1)
    return [
        HistoricalQuote(
            date=(today - timedelta(days=idx)).isoformat(),
            open=100.0 + idx,
            high=101.0 + idx,
            low=99.0 + idx,
            close=100.5 + idx,
            volume=1000000 + idx * 1000,
        )
        for idx in reversed(range(days))
    ]


def test_generate_features_for_ticker_inserts_feature_rows() -> None:
    repository = FakeFeatureRepository(history=make_history(30))
    service = FeatureEngineeringService(repository)

    result = service.generate_features_for_ticker("AAPL")

    assert result.features_generated > 0
    assert result.features_skipped == 0
    assert result.processing_time_ms >= 0
    assert repository.committed is True
    assert repository.rolled_back is False
    assert len(repository.feature_rows) > 0


def test_generate_features_for_tracked_returns_error_if_no_history() -> None:
    repository = FakeFeatureRepository(history=[])
    service = FeatureEngineeringService(repository)

    results = service.generate_features_for_tracked()

    assert len(results) == 1
    assert results[0].ticker == "AAPL"
    assert results[0].features_generated == 0
    assert results[0].error is not None
    assert repository.committed is False
