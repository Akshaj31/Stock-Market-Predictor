from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.market import Company, CompanyFundamental, StockFeature, StockPrice, TrackedStock
from app.schemas.backtest import ForwardReturn
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote
from app.schemas.tracked_stock import TrackedStockRead


@dataclass(frozen=True)
class CompanyUpsertResult:
    company: Company
    created: bool


@dataclass(frozen=True)
class PriceUpsertResult:
    inserted: int
    skipped: int
    start_date: str | None
    end_date: str | None


@dataclass(frozen=True)
class FundamentalUpsertResult:
    inserted: bool
    skipped: bool


@dataclass(frozen=True)
class FeatureUpsertResult:
    inserted: int
    skipped: int
    start_date: str | None
    end_date: str | None


class MarketDataRepository(ABC):
    @abstractmethod
    def upsert_company(self, quote: StockQuote) -> CompanyUpsertResult:
        raise NotImplementedError

    @abstractmethod
    def upsert_prices(
        self,
        company: Company,
        prices: Iterable[HistoricalQuote],
        source: str = "yahoo",
    ) -> PriceUpsertResult:
        raise NotImplementedError

    @abstractmethod
    def upsert_fundamentals(self, company: Company, fundamentals: dict[str, Any]) -> FundamentalUpsertResult:
        raise NotImplementedError

    @abstractmethod
    def get_company_by_ticker(self, ticker: str) -> Company | None:
        raise NotImplementedError

    @abstractmethod
    def get_existing_feature_dates(self, company: Company, source: str = "yahoo") -> set[date]:
        raise NotImplementedError

    @abstractmethod
    def upsert_stock_features(
        self,
        company: Company,
        features: Iterable[dict[str, Any]],
        source: str = "yahoo",
    ) -> FeatureUpsertResult:
        raise NotImplementedError

    @abstractmethod
    def get_history(self, ticker: str, source: str = "yahoo") -> list[HistoricalQuote]:
        raise NotImplementedError

    @abstractmethod
    def get_history_until(self, ticker: str, as_of_date: date, source: str = "yahoo") -> list[HistoricalQuote]:
        raise NotImplementedError

    @abstractmethod
    def get_forward_return(
        self,
        ticker: str,
        as_of_date: date,
        horizon_days: int,
        source: str = "yahoo",
    ) -> ForwardReturn | None:
        raise NotImplementedError

    @abstractmethod
    def get_features_for_ticker(
        self, ticker: str, limit: int = 100, offset: int = 0, source: str = "yahoo"
    ) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def track_stock(self, ticker: str, notes: str | None = None) -> TrackedStockRead:
        raise NotImplementedError

    @abstractmethod
    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        raise NotImplementedError

    @abstractmethod
    def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback(self) -> None:
        raise NotImplementedError


class SqlAlchemyMarketDataRepository(MarketDataRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_company(self, quote: StockQuote) -> CompanyUpsertResult:
        ticker = quote.ticker.strip().upper()
        company = self.db.scalar(select(Company).where(Company.ticker == ticker))
        created = company is None

        if company is None:
            company = Company(ticker=ticker)
            self.db.add(company)

        company.name = quote.company_name
        company.exchange = quote.exchange
        company.currency = quote.currency
        company.sector = quote.sector
        company.industry = quote.industry

        self.db.flush()
        self._link_tracked_stock(company)
        return CompanyUpsertResult(company=company, created=created)

    def upsert_prices(
        self,
        company: Company,
        prices: Iterable[HistoricalQuote],
        source: str = "yahoo",
    ) -> PriceUpsertResult:
        inserted = 0
        skipped = 0
        seen_dates: list[date] = []

        for price in prices:
            price_date = date.fromisoformat(price.date)
            seen_dates.append(price_date)
            existing = self.db.scalar(
                select(StockPrice).where(
                    StockPrice.company_id == company.id,
                    StockPrice.date == price_date,
                    StockPrice.source == source,
                )
            )

            if existing is not None:
                skipped += 1
                continue

            self.db.add(
                StockPrice(
                    company_id=company.id,
                    date=price_date,
                    open=self._to_decimal(price.open),
                    high=self._to_decimal(price.high),
                    low=self._to_decimal(price.low),
                    close=self._to_decimal(price.close),
                    volume=price.volume,
                    source=source,
                )
            )
            inserted += 1

        self.db.flush()
        return PriceUpsertResult(
            inserted=inserted,
            skipped=skipped,
            start_date=min(seen_dates).isoformat() if seen_dates else None,
            end_date=max(seen_dates).isoformat() if seen_dates else None,
        )

    def upsert_fundamentals(self, company: Company, fundamentals: dict[str, Any]) -> FundamentalUpsertResult:
        as_of_date = date.fromisoformat(fundamentals.get("as_of_date", date.today().isoformat()))
        existing = self.db.scalar(
            select(CompanyFundamental).where(
                CompanyFundamental.company_id == company.id,
                CompanyFundamental.as_of_date == as_of_date,
            )
        )

        if existing is not None:
            return FundamentalUpsertResult(inserted=False, skipped=True)

        self.db.add(
            CompanyFundamental(
                company_id=company.id,
                as_of_date=as_of_date,
                pe_ratio=fundamentals.get("pe_ratio"),
                pb_ratio=fundamentals.get("pb_ratio"),
                dividend_yield=fundamentals.get("dividend_yield"),
                roe=fundamentals.get("roe"),
                roa=fundamentals.get("roa"),
                debt_to_equity=fundamentals.get("debt_to_equity"),
                current_ratio=fundamentals.get("current_ratio"),
                quick_ratio=fundamentals.get("quick_ratio"),
                profit_margin=fundamentals.get("profit_margin"),
                gross_margin=fundamentals.get("gross_margin"),
                revenue_per_share=fundamentals.get("revenue_per_share"),
                book_value_per_share=fundamentals.get("book_value_per_share"),
                earnings_per_share=fundamentals.get("earnings_per_share"),
                forward_eps=fundamentals.get("forward_eps"),
                peg_ratio=fundamentals.get("peg_ratio"),
                beta=fundamentals.get("beta"),
            )
        )
        self.db.flush()
        return FundamentalUpsertResult(inserted=True, skipped=False)

    def get_company_by_ticker(self, ticker: str) -> Company | None:
        return self.db.scalar(select(Company).where(Company.ticker == ticker.strip().upper()))

    def get_existing_feature_dates(self, company: Company, source: str = "yahoo") -> set[date]:
        rows = self.db.scalars(
            select(StockFeature.date)
            .where(StockFeature.company_id == company.id, StockFeature.source == source)
        ).all()
        return set(rows)

    def upsert_stock_features(
        self,
        company: Company,
        features: Iterable[dict[str, Any]],
        source: str = "yahoo",
    ) -> FeatureUpsertResult:
        inserted = 0
        skipped = 0
        seen_dates: list[date] = []
        existing_dates = self.get_existing_feature_dates(company, source=source)

        for row in features:
            feature_date = date.fromisoformat(row["date"])
            if feature_date in existing_dates:
                skipped += 1
                continue

            self.db.add(
                StockFeature(
                    company_id=company.id,
                    date=feature_date,
                    source=source,
                    daily_return=row.get("daily_return"),
                    weekly_return=row.get("weekly_return"),
                    monthly_return=row.get("monthly_return"),
                    sma20=row.get("sma20"),
                    sma50=row.get("sma50"),
                    sma100=row.get("sma100"),
                    sma200=row.get("sma200"),
                    ema20=row.get("ema20"),
                    ema50=row.get("ema50"),
                    rsi14=row.get("rsi14"),
                    macd=row.get("macd"),
                    macd_signal=row.get("macd_signal"),
                    macd_histogram=row.get("macd_histogram"),
                    bollinger_upper=row.get("bollinger_upper"),
                    bollinger_lower=row.get("bollinger_lower"),
                    atr14=row.get("atr14"),
                    volatility20=row.get("volatility20"),
                    price_vs_52w_high=row.get("price_vs_52w_high"),
                    volume_ma20=row.get("volume_ma20"),
                    volume_change=row.get("volume_change"),
                )
            )
            inserted += 1
            seen_dates.append(feature_date)

        self.db.flush()
        return FeatureUpsertResult(
            inserted=inserted,
            skipped=skipped,
            start_date=min(seen_dates).isoformat() if seen_dates else None,
            end_date=max(seen_dates).isoformat() if seen_dates else None,
        )

    def get_history(self, ticker: str, source: str = "yahoo") -> list[HistoricalQuote]:
        rows = self.db.scalars(
            select(StockPrice)
            .join(StockPrice.company)
            .where(Company.ticker == ticker.strip().upper(), StockPrice.source == source)
            .order_by(StockPrice.date.asc())
        ).all()

        return [
            HistoricalQuote(
                date=row.date.isoformat(),
                open=float(row.open),
                high=float(row.high),
                low=float(row.low),
                close=float(row.close),
                volume=row.volume,
            )
            for row in rows
        ]

    def get_history_until(self, ticker: str, as_of_date: date, source: str = "yahoo") -> list[HistoricalQuote]:
        rows = self.db.scalars(
            select(StockPrice)
            .join(StockPrice.company)
            .where(
                Company.ticker == ticker.strip().upper(),
                StockPrice.source == source,
                StockPrice.date <= as_of_date,
            )
            .order_by(StockPrice.date.asc())
        ).all()

        return [self._to_historical_quote(row) for row in rows]

    def get_forward_return(
        self,
        ticker: str,
        as_of_date: date,
        horizon_days: int,
        source: str = "yahoo",
    ) -> ForwardReturn | None:
        ticker_symbol = ticker.strip().upper()
        end_limit = as_of_date + timedelta(days=horizon_days)
        start_row = self.db.scalar(
            select(StockPrice)
            .join(StockPrice.company)
            .where(
                Company.ticker == ticker_symbol,
                StockPrice.source == source,
                StockPrice.date <= as_of_date,
            )
            .order_by(StockPrice.date.desc())
            .limit(1)
        )
        end_row = self.db.scalar(
            select(StockPrice)
            .join(StockPrice.company)
            .where(
                Company.ticker == ticker_symbol,
                StockPrice.source == source,
                StockPrice.date > as_of_date,
                StockPrice.date <= end_limit,
            )
            .order_by(StockPrice.date.desc())
            .limit(1)
        )

        if start_row is None or end_row is None:
            return None

        start_price = float(start_row.close)
        end_price = float(end_row.close)
        return ForwardReturn(
            ticker=ticker_symbol,
            as_of_date=as_of_date.isoformat(),
            horizon_days=horizon_days,
            start_date=start_row.date.isoformat(),
            end_date=end_row.date.isoformat(),
            start_price=start_price,
            end_price=end_price,
            return_pct=((end_price - start_price) / start_price) * 100,
        )

    def get_features_for_ticker(
        self, ticker: str, limit: int = 100, offset: int = 0, source: str = "yahoo"
    ) -> list[dict[str, Any]]:
        rows = self.db.scalars(
            select(StockFeature)
            .join(StockFeature.company)
            .where(Company.ticker == ticker.strip().upper(), StockFeature.source == source)
            .order_by(StockFeature.date.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return [
            {
                "date": row.date.isoformat(),
                "source": row.source,
                "daily_return": float(row.daily_return) if row.daily_return else None,
                "weekly_return": float(row.weekly_return) if row.weekly_return else None,
                "monthly_return": float(row.monthly_return) if row.monthly_return else None,
                "sma20": float(row.sma20) if row.sma20 else None,
                "sma50": float(row.sma50) if row.sma50 else None,
                "sma100": float(row.sma100) if row.sma100 else None,
                "sma200": float(row.sma200) if row.sma200 else None,
                "ema20": float(row.ema20) if row.ema20 else None,
                "ema50": float(row.ema50) if row.ema50 else None,
                "rsi14": float(row.rsi14) if row.rsi14 else None,
                "macd": float(row.macd) if row.macd else None,
                "macd_signal": float(row.macd_signal) if row.macd_signal else None,
                "macd_histogram": float(row.macd_histogram) if row.macd_histogram else None,
                "bollinger_upper": float(row.bollinger_upper) if row.bollinger_upper else None,
                "bollinger_lower": float(row.bollinger_lower) if row.bollinger_lower else None,
                "atr14": float(row.atr14) if row.atr14 else None,
                "volatility20": float(row.volatility20) if row.volatility20 else None,
                "price_vs_52w_high": float(row.price_vs_52w_high) if row.price_vs_52w_high else None,
                "volume_ma20": float(row.volume_ma20) if row.volume_ma20 else None,
                "volume_change": float(row.volume_change) if row.volume_change else None,
            }
            for row in rows
        ]

    def track_stock(self, ticker: str, notes: str | None = None) -> TrackedStockRead:
        ticker_symbol = ticker.strip().upper()
        tracked_stock = self.db.scalar(select(TrackedStock).where(TrackedStock.ticker == ticker_symbol))

        if tracked_stock is None:
            tracked_stock = TrackedStock(ticker=ticker_symbol)
            self.db.add(tracked_stock)

        tracked_stock.active = True
        tracked_stock.notes = notes
        company = self.db.scalar(select(Company).where(Company.ticker == ticker_symbol))
        if company is not None:
            tracked_stock.company_id = company.id

        self.db.flush()
        return self._to_tracked_stock_read(tracked_stock)

    def list_tracked_stocks(self, active_only: bool = True) -> list[TrackedStockRead]:
        query = select(TrackedStock).order_by(TrackedStock.ticker.asc())
        if active_only:
            query = query.where(TrackedStock.active.is_(True))

        return [self._to_tracked_stock_read(row) for row in self.db.scalars(query).all()]

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def _to_decimal(self, value: float) -> Decimal:
        return Decimal(str(value))

    def _to_historical_quote(self, row: StockPrice) -> HistoricalQuote:
        return HistoricalQuote(
            date=row.date.isoformat(),
            open=float(row.open),
            high=float(row.high),
            low=float(row.low),
            close=float(row.close),
            volume=row.volume,
        )

    def _to_tracked_stock_read(self, row: TrackedStock) -> TrackedStockRead:
        return TrackedStockRead(ticker=row.ticker, active=row.active, notes=row.notes)

    def _link_tracked_stock(self, company: Company) -> None:
        tracked_stock = self.db.scalar(select(TrackedStock).where(TrackedStock.ticker == company.ticker))
        if tracked_stock is not None:
            tracked_stock.company_id = company.id
