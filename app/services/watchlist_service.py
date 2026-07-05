from app.repositories.market_data_repository import MarketDataRepository
from app.schemas.tracked_stock import TrackedStockRead


class WatchlistService:
    def __init__(self, repository: MarketDataRepository) -> None:
        self.repository = repository

    def track_stock(self, ticker: str, notes: str | None = None) -> TrackedStockRead:
        try:
            tracked_stock = self.repository.track_stock(ticker, notes=notes)
            self.repository.commit()
            return tracked_stock
        except Exception:
            self.repository.rollback()
            raise

    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        return self.repository.list_tracked_stocks(active_only=active_only)
