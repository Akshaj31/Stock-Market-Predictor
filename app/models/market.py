from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Float, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255))
    exchange: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str | None] = mapped_column(String(16))
    sector: Mapped[str | None] = mapped_column(String(128))
    industry: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    prices: Mapped[list["StockPrice"]] = relationship(
        back_populates="company",
        cascade="all, delete-orphan",
    )
    tracked_stock: Mapped["TrackedStock | None"] = relationship(back_populates="company")


class StockPrice(Base):
    __tablename__ = "stock_prices"
    __table_args__ = (
        UniqueConstraint("company_id", "date", "source", name="uq_stock_prices_company_date_source"),
        Index("ix_stock_prices_company_date", "company_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date)
    open: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    high: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    low: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    close: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    volume: Mapped[int] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(String(64), default="yahoo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    company: Mapped[Company] = relationship(back_populates="prices")


class TrackedStock(Base):
    __tablename__ = "tracked_stocks"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), unique=True)
    ticker: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    company: Mapped[Company | None] = relationship(back_populates="tracked_stock")


class CompanyFundamental(Base):
    __tablename__ = "company_fundamentals"
    __table_args__ = (
        UniqueConstraint("company_id", "as_of_date", name="uq_fundamentals_company_date"),
        Index("ix_fundamentals_company_date", "company_id", "as_of_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    as_of_date: Mapped[date] = mapped_column(Date)
    pe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    pb_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    dividend_yield: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    roe: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    roa: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    debt_to_equity: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    current_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    quick_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    profit_margin: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    gross_margin: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    revenue_per_share: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    book_value_per_share: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    earnings_per_share: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    forward_eps: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    peg_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    beta: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    company: Mapped[Company] = relationship()


class StockFeature(Base):
    __tablename__ = "stock_features"
    __table_args__ = (
        UniqueConstraint("company_id", "date", "source", name="uq_stock_features_company_date_source"),
        Index("ix_stock_features_company_date", "company_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(64), default="yahoo")
    daily_return: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    weekly_return: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    monthly_return: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    sma20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    sma50: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    sma100: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    sma200: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    ema20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    ema50: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    rsi14: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd_signal: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd_histogram: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bollinger_upper: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bollinger_lower: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    atr14: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volatility20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    price_vs_52w_high: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volume_ma20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volume_change: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    company: Mapped[Company] = relationship()


class NewsArticle(Base):
    __tablename__ = "news_articles"
    __table_args__ = (
        Index("ix_news_articles_ticker", "ticker"),
        Index("ix_news_articles_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str | None] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(512))
    summary: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(100))
    url: Mapped[str | None] = mapped_column(String(512), unique=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_content: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class NewsAnalysis(Base):
    __tablename__ = "news_analysis"
    __table_args__ = (
        Index("ix_news_analysis_article_id", "article_id"),
        Index("ix_news_analysis_generated_at", "generated_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("news_articles.id", ondelete="CASCADE"))
    summary: Mapped[str | None] = mapped_column(Text)
    bullish_points: Mapped[str | None] = mapped_column(Text)
    bearish_points: Mapped[str | None] = mapped_column(Text)
    companies_affected: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    topics: Mapped[str | None] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ResearchNote(Base):
    __tablename__ = "research_notes"
    __table_args__ = (
        Index("ix_research_notes_ticker", "ticker"),
        Index("ix_research_notes_generated_at", "generated_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(20))
    summary: Mapped[str | None] = mapped_column(Text)
    positive_points: Mapped[str | None] = mapped_column(Text)
    negative_points: Mapped[str | None] = mapped_column(Text)
    observations: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    news_dates_included: Mapped[str | None] = mapped_column(String(512))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
