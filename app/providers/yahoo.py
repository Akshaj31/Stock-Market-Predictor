from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import yfinance as yf

from app.exceptions import InvalidTickerError, ProviderError
from app.providers.base import MarketDataProvider


class YahooFinanceProvider(MarketDataProvider):
    def get_quote(self, ticker: str) -> dict[str, Any]:
        ticker_symbol = self._normalize_ticker(ticker)
        ticker_obj = yf.Ticker(ticker_symbol)

        try:
            info = ticker_obj.get_info()
        except Exception as exc:
            raise ProviderError(f"Yahoo Finance quote lookup failed for '{ticker_symbol}'") from exc

        if not info or info.get("regularMarketPrice") is None:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' not found")

        timestamp = info.get("regularMarketTime")
        if timestamp:
            timestamp = datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()
        else:
            timestamp = datetime.now(timezone.utc).isoformat()

        return {
            "ticker": info.get("symbol", ticker_symbol),
            "company_name": info.get("longName") or info.get("shortName") or "Unknown",
            "current_price": info.get("regularMarketPrice"),
            "previous_close": info.get("regularMarketPreviousClose"),
            "day_high": info.get("dayHigh"),
            "day_low": info.get("dayLow"),
            "volume": info.get("volume"),
            "market_cap": info.get("marketCap"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "exchange": info.get("exchange") or info.get("fullExchangeName"),
            "currency": info.get("currency"),
            "timestamp": timestamp,
        }

    def get_history(self, ticker: str, period: str) -> list[dict[str, Any]]:
        ticker_symbol = self._normalize_ticker(ticker)
        ticker_obj = yf.Ticker(ticker_symbol)

        try:
            data = ticker_obj.history(period=period, auto_adjust=False)
        except Exception as exc:
            raise ProviderError(f"Yahoo Finance history lookup failed for '{ticker_symbol}'") from exc

        if data.empty:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' not found or no historical data available")

        rows: list[dict[str, Any]] = []
        for index, row in data.iterrows():
            if any(self._is_missing(row[column]) for column in ("Open", "High", "Low", "Close", "Volume")):
                continue

            rows.append(
                {
                    "date": index.date().isoformat(),
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"]),
                }
            )

        if not rows:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' has no usable historical data")

        return rows

    def _normalize_ticker(self, ticker: str) -> str:
        ticker_symbol = ticker.strip().upper()
        if not ticker_symbol:
            raise InvalidTickerError("Ticker symbol is required")
        return ticker_symbol

    def _is_missing(self, value: Any) -> bool:
        if value is None:
            return True

        try:
            return bool(value != value)
        except TypeError:
            return False

    def get_fundamentals(self, ticker: str) -> dict[str, Any]:
        """Fetch fundamentals from Yahoo Finance."""
        ticker_symbol = self._normalize_ticker(ticker)
        ticker_obj = yf.Ticker(ticker_symbol)

        try:
            info = ticker_obj.get_info()
        except Exception as exc:
            raise ProviderError(f"Yahoo Finance fundamentals lookup failed for '{ticker_symbol}'") from exc

        if not info:
            raise InvalidTickerError(f"Ticker '{ticker_symbol}' not found")

        return {
            "ticker": ticker_symbol,
            "as_of_date": datetime.now(timezone.utc).date().isoformat(),
            "pe_ratio": self._safe_decimal(info.get("trailingPE")),
            "pb_ratio": self._safe_decimal(info.get("priceToBook")),
            "dividend_yield": self._safe_decimal(info.get("dividendYield")),
            "roe": self._safe_decimal(info.get("returnOnEquity")),
            "roa": self._safe_decimal(info.get("returnOnAssets")),
            "debt_to_equity": self._safe_decimal(info.get("debtToEquity")),
            "current_ratio": self._safe_decimal(info.get("currentRatio")),
            "quick_ratio": self._safe_decimal(info.get("quickRatio")),
            "profit_margin": self._safe_decimal(info.get("profitMargins")),
            "gross_margin": self._safe_decimal(info.get("grossMargins")),
            "revenue_per_share": self._safe_decimal(info.get("revenuePerShare")),
            "book_value_per_share": self._safe_decimal(info.get("bookValue")),
            "earnings_per_share": self._safe_decimal(info.get("trailingEps")),
            "forward_eps": self._safe_decimal(info.get("forwardEps")),
            "peg_ratio": self._safe_decimal(info.get("pegRatio")),
            "beta": self._safe_decimal(info.get("beta")),
        }

    def _safe_decimal(self, value: Any) -> Decimal | None:
        """Safely convert a value to Decimal, handling None and invalid types."""
        if value is None:
            return None
        try:
            return Decimal(str(value))
        except (ValueError, TypeError):
            return None
