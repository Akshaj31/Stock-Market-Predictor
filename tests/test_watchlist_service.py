from typing import Iterable

from app.repositories.market_data_repository import CompanyUpsertResult, MarketDataRepository, PriceUpsertResult
from app.schemas.backtest import ForwardReturn
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote
from app.schemas.tracked_stock import TrackedStockRead
from app.services.watchlist_service import WatchlistService


class FakeRepository(MarketDataRepository):
    def __init__(self) -> None:
        self.tracked_stocks: list[TrackedStockRead] = []
        self.committed = False
        self.rolled_back = False

    def upsert_company(self, quote: StockQuote) -> CompanyUpsertResult:
        raise NotImplementedError

    def upsert_prices(
        self,
        company,
        prices: Iterable[HistoricalQuote],
        source: str = "yahoo",
    ) -> PriceUpsertResult:
        raise NotImplementedError

    def get_history(self, ticker: str, source: str = "yahoo") -> list[HistoricalQuote]:
        return []

    def get_history_until(self, ticker: str, as_of_date, source: str = "yahoo") -> list[HistoricalQuote]:
        return []

    def get_forward_return(
        self,
        ticker: str,
        as_of_date,
        horizon_days: int,
        source: str = "yahoo",
    ) -> ForwardReturn | None:
        return None

    def track_stock(self, ticker: str, notes: str | None = None) -> TrackedStockRead:
        tracked_stock = TrackedStockRead(ticker=ticker.upper(), active=True, notes=notes)
        self.tracked_stocks.append(tracked_stock)
        return tracked_stock

    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        return self.tracked_stocks

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True


def test_watchlist_service_tracks_stock() -> None:
    repository = FakeRepository()
    service = WatchlistService(repository)

    tracked_stock = service.track_stock("aapl", notes="Core holding")

    assert tracked_stock == TrackedStockRead(ticker="AAPL", active=True, notes="Core holding")
    assert service.list_tracked_stocks() == [tracked_stock]
    assert repository.committed is True
    assert repository.rolled_back is False
