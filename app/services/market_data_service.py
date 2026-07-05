from app.providers.base import MarketDataProvider
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote


class MarketDataService:
    def __init__(self, provider: MarketDataProvider) -> None:
        self.provider = provider

    def fetch_quote(self, ticker: str) -> StockQuote:
        raw_quote = self.provider.get_quote(ticker)
        return StockQuote(**raw_quote)

    def fetch_history(self, ticker: str, period: str) -> list[HistoricalQuote]:
        raw_history = self.provider.get_history(ticker, period)
        return [HistoricalQuote(**row) for row in raw_history]
