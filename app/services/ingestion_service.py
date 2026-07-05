from __future__ import annotations

from app.providers.base import MarketDataProvider
from app.repositories.market_data_repository import MarketDataRepository
from app.schemas.history import HistoricalQuote
from app.schemas.ingestion import IngestionResult
from app.schemas.stock import StockQuote


class MarketDataIngestionService:
    def __init__(
        self,
        provider: MarketDataProvider,
        repository: MarketDataRepository,
        source: str = "yahoo",
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.source = source

    def ingest_ticker_history(self, ticker: str, period: str = "5y") -> IngestionResult:
        try:
            quote = StockQuote(**self.provider.get_quote(ticker))
            history = [HistoricalQuote(**row) for row in self.provider.get_history(ticker, period)]

            company_result = self.repository.upsert_company(quote)
            price_result = self.repository.upsert_prices(company_result.company, history, source=self.source)
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise

        return IngestionResult(
            ticker=quote.ticker,
            period=period,
            source=self.source,
            company_created=company_result.created,
            rows_fetched=len(history),
            prices_inserted=price_result.inserted,
            prices_skipped=price_result.skipped,
            start_date=price_result.start_date,
            end_date=price_result.end_date,
        )

    def ingest_ticker_with_fundamentals(self, ticker: str, period: str = "5y") -> IngestionResult:
        try:
            quote = StockQuote(**self.provider.get_quote(ticker))
            history = [HistoricalQuote(**row) for row in self.provider.get_history(ticker, period)]
            fundamentals = self.provider.get_fundamentals(ticker)

            company_result = self.repository.upsert_company(quote)
            price_result = self.repository.upsert_prices(company_result.company, history, source=self.source)
            self.repository.upsert_fundamentals(company_result.company, fundamentals)
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise

        return IngestionResult(
            ticker=quote.ticker,
            period=period,
            source=self.source,
            company_created=company_result.created,
            rows_fetched=len(history),
            prices_inserted=price_result.inserted,
            prices_skipped=price_result.skipped,
            start_date=price_result.start_date,
            end_date=price_result.end_date,
        )

    def ingest_all_tracked(self, period: str = "5y") -> list[IngestionResult]:
        """Batch ingest all tracked stocks."""
        tracked_stocks = self.repository.list_tracked_stocks(active_only=True)
        results = []

        for tracked in tracked_stocks:
            try:
                result = self.ingest_ticker_with_fundamentals(tracked.ticker, period)
                results.append(result)
            except Exception as exc:
                results.append(
                    IngestionResult(
                        ticker=tracked.ticker,
                        period=period,
                        source=self.source,
                        company_created=False,
                        rows_fetched=0,
                        prices_inserted=0,
                        prices_skipped=0,
                        start_date=None,
                        end_date=None,
                        error=str(exc),
                    )
                )

        return results
