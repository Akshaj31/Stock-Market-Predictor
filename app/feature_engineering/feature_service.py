from __future__ import annotations

import time
from typing import Any

from app.exceptions import InvalidTickerError
from app.feature_engineering.indicators import compute_feature_frame, to_feature_rows
from app.repositories.market_data_repository import MarketDataRepository, FeatureUpsertResult
from app.schemas.feature import FeatureGenerationResult
from app.schemas.history import HistoricalQuote


class FeatureEngineeringService:
    def __init__(self, repository: MarketDataRepository, source: str = "yahoo") -> None:
        self.repository = repository
        self.source = source

    def generate_features_for_ticker(self, ticker: str, source: str | None = None) -> FeatureGenerationResult:
        source = source or self.source
        ticker_symbol = ticker.strip().upper()

        company = self.repository.get_company_by_ticker(ticker_symbol)
        if company is None:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' has no company record in the database")

        history = self.repository.get_history(ticker_symbol, source=source)
        if not history:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' has no historical data")

        feature_frame = compute_feature_frame(history)
        feature_rows = to_feature_rows(feature_frame)

        start_time = time.perf_counter()
        upsert_result = self.repository.upsert_stock_features(company, feature_rows, source=source)
        self.repository.commit()
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)

        return FeatureGenerationResult(
            ticker=ticker_symbol,
            features_generated=upsert_result.inserted,
            features_skipped=upsert_result.skipped,
            processing_time_ms=elapsed_ms,
            error=None,
        )

    def generate_features_for_tracked(self, source: str | None = None) -> list[FeatureGenerationResult]:
        source = source or self.source
        tracked_stocks = self.repository.list_tracked_stocks(active_only=True)
        results: list[FeatureGenerationResult] = []

        for tracked in tracked_stocks:
            try:
                result = self.generate_features_for_ticker(tracked.ticker, source=source)
                results.append(result)
            except Exception as exc:
                results.append(
                    FeatureGenerationResult(
                        ticker=tracked.ticker.strip().upper(),
                        features_generated=0,
                        features_skipped=0,
                        processing_time_ms=0,
                        error=str(exc),
                    )
                )

        return results
