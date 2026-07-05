from datetime import date

from sqlalchemy import select, create_engine
from sqlalchemy.orm import Session

from app.models import Base, Company, StockPrice
from app.repositories.market_data_repository import SqlAlchemyMarketDataRepository
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote


def test_repository_upserts_company_and_prices() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SqlAlchemyMarketDataRepository(session)
        quote = StockQuote(
            ticker="AAPL",
            company_name="Apple Inc.",
            current_price=210.0,
            previous_close=209.0,
            day_high=212.0,
            day_low=208.0,
            volume=1000000,
            market_cap=3000000000000,
            sector="Technology",
            industry="Consumer Electronics",
            exchange="NMS",
            currency="USD",
            timestamp="2026-07-02T00:00:00+00:00",
        )
        prices = [
            HistoricalQuote(
                date="2026-07-01",
                open=200.0,
                high=212.0,
                low=198.0,
                close=210.0,
                volume=1000000,
            )
        ]

        company_result = repository.upsert_company(quote)
        price_result = repository.upsert_prices(company_result.company, prices)
        session.commit()

        history = repository.get_history("aapl")

    assert company_result.created is True
    assert price_result.inserted == 1
    assert price_result.skipped == 0
    assert history == prices


def test_repository_skips_existing_prices() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SqlAlchemyMarketDataRepository(session)
        quote = StockQuote(
            ticker="AAPL",
            company_name="Apple Inc.",
            current_price=210.0,
            previous_close=209.0,
            day_high=212.0,
            day_low=208.0,
            volume=1000000,
            market_cap=3000000000000,
            sector="Technology",
            industry="Consumer Electronics",
            exchange="NMS",
            currency="USD",
            timestamp="2026-07-02T00:00:00+00:00",
        )
        prices = [
            HistoricalQuote(
                date="2026-07-01",
                open=200.0,
                high=212.0,
                low=198.0,
                close=210.0,
                volume=1000000,
            )
        ]

        company = repository.upsert_company(quote).company
        first_result = repository.upsert_prices(company, prices)
        second_result = repository.upsert_prices(company, prices)
        session.commit()

        price_count = len(session.scalars(select(StockPrice)).all())

    assert first_result.inserted == 1
    assert first_result.skipped == 0
    assert second_result.inserted == 0
    assert second_result.skipped == 1
    assert price_count == 1


def test_repository_tracks_stocks_and_links_existing_company() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = SqlAlchemyMarketDataRepository(session)
        quote = StockQuote(
            ticker="AAPL",
            company_name="Apple Inc.",
            current_price=210.0,
            previous_close=209.0,
            day_high=212.0,
            day_low=208.0,
            volume=1000000,
            market_cap=3000000000000,
            sector="Technology",
            industry="Consumer Electronics",
            exchange="NMS",
            currency="USD",
            timestamp="2026-07-02T00:00:00+00:00",
        )

        repository.upsert_company(quote)
        tracked_stock = repository.track_stock("aapl", notes="Core test stock")
        tracked_stocks = repository.list_tracked_stocks()
        session.commit()

    assert tracked_stock.ticker == "AAPL"
    assert tracked_stock.active is True
    assert tracked_stock.notes == "Core test stock"
    assert tracked_stocks == [tracked_stock]


def test_repository_returns_point_in_time_history_and_forward_return() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        company = Company(ticker="AAPL", name="Apple Inc.")
        session.add(company)
        session.flush()
        session.add_all(
            [
                StockPrice(
                    company_id=company.id,
                    date=date(2024, 1, 2),
                    open=100,
                    high=101,
                    low=99,
                    close=100,
                    volume=1000,
                    source="yahoo",
                ),
                StockPrice(
                    company_id=company.id,
                    date=date(2024, 1, 31),
                    open=110,
                    high=111,
                    low=109,
                    close=110,
                    volume=1200,
                    source="yahoo",
                ),
                StockPrice(
                    company_id=company.id,
                    date=date(2024, 7, 1),
                    open=130,
                    high=131,
                    low=129,
                    close=130,
                    volume=1500,
                    source="yahoo",
                ),
            ]
        )
        session.commit()

        repository = SqlAlchemyMarketDataRepository(session)
        history = repository.get_history_until("aapl", date(2024, 1, 31))
        forward_return = repository.get_forward_return("aapl", date(2024, 1, 31), horizon_days=183)

    assert [row.date for row in history] == ["2024-01-02", "2024-01-31"]
    assert forward_return is not None
    assert forward_return.start_date == "2024-01-31"
    assert forward_return.end_date == "2024-07-01"
    assert forward_return.return_pct == 18.181818181818183
