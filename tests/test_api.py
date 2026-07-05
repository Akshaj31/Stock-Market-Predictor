from typing import Any

from fastapi.testclient import TestClient

from app.api.routes import get_feature_engineering_service, get_market_data_provider
from app.exceptions import InvalidTickerError, ProviderError
from app.main import app
from app.providers.base import MarketDataProvider
from app.schemas.feature import FeatureGenerationResult


class FakeProvider(MarketDataProvider):
    def get_quote(self, ticker: str) -> dict[str, Any]:
        if ticker == "MISSING":
            raise InvalidTickerError("Ticker 'MISSING' not found")
        if ticker == "FAIL":
            raise ProviderError("Provider unavailable")

        return {
            "ticker": ticker,
            "company_name": "Example Corp",
            "current_price": 123.45,
            "previous_close": 120.0,
            "day_high": 125.0,
            "day_low": 119.5,
            "volume": 1000000,
            "market_cap": 1000000000,
            "sector": "Technology",
            "industry": "Software",
            "exchange": "NMS",
            "currency": "USD",
            "timestamp": "2026-07-02T00:00:00+00:00",
        }

    def get_history(self, ticker: str, period: str) -> list[dict[str, Any]]:
        if ticker == "MISSING":
            raise InvalidTickerError("Ticker 'MISSING' not found or no historical data available")

        return [
            {
                "date": "2026-07-01",
                "open": 100.0,
                "high": 110.0,
                "low": 99.0,
                "close": 108.0,
                "volume": 10000,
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


def client() -> TestClient:
    app.dependency_overrides[get_market_data_provider] = lambda: FakeProvider()
    return TestClient(app)


class FakeFeatureEngineeringService:
    def generate_features_for_ticker(self, ticker: str) -> FeatureGenerationResult:
        return FeatureGenerationResult(
            ticker=ticker.upper(),
            features_generated=1,
            features_skipped=0,
            processing_time_ms=1,
            error=None,
        )

    def generate_features_for_tracked(self) -> list[FeatureGenerationResult]:
        return [
            FeatureGenerationResult(
                ticker="AAPL",
                features_generated=1,
                features_skipped=0,
                processing_time_ms=1,
                error=None,
            )
        ]


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_get_stock_quote_returns_provider_quote() -> None:
    response = client().get("/stocks/AAPL")

    assert response.status_code == 200
    assert response.json()["ticker"] == "AAPL"
    assert response.json()["company_name"] == "Example Corp"


def test_get_stock_quote_returns_404_for_invalid_ticker() -> None:
    response = client().get("/stocks/MISSING")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_get_stock_quote_returns_503_for_provider_error() -> None:
    response = client().get("/stocks/FAIL")

    assert response.status_code == 503
    assert response.json()["detail"] == "Provider unavailable"


def test_get_stock_history_returns_ohlcv_rows() -> None:
    response = client().get("/stocks/AAPL/history?period=1y")

    assert response.status_code == 200
    assert response.json() == [
        {
            "date": "2026-07-01",
            "open": 100.0,
            "high": 110.0,
            "low": 99.0,
            "close": 108.0,
            "volume": 10000,
        }
    ]


def test_watchlist_features_endpoint_returns_feature_results() -> None:
    app.dependency_overrides[get_feature_engineering_service] = lambda: FakeFeatureEngineeringService()

    response = client().post("/stocks/watchlist/features")

    assert response.status_code == 200
    assert response.json() == [
        {
            "ticker": "AAPL",
            "features_generated": 1,
            "features_skipped": 0,
            "processing_time_ms": 1,
            "error": None,
        }
    ]


def test_get_stock_features_returns_404_when_no_features() -> None:
    response = client().get("/stocks/MISSING/features")

    assert response.status_code == 404
    assert "no computed features" in response.json()["detail"]
