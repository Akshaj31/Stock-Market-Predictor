from __future__ import annotations

import click

from app.db.session import SessionLocal
from app.repositories.market_data_repository import SqlAlchemyMarketDataRepository
from app.services.watchlist_service import WatchlistService


@click.command()
@click.argument("ticker")
@click.option("--notes", default=None, help="Optional notes for the tracked stock")
def track_cmd(ticker: str, notes: str | None) -> None:
    """Add or update a tracked stock."""
    db = SessionLocal()
    try:
        repository = SqlAlchemyMarketDataRepository(db)
        service = WatchlistService(repository)
        tracked = service.track_stock(ticker, notes=notes)

        click.echo(f"Tracked {tracked.ticker} (active={tracked.active})")
        if tracked.notes:
            click.echo(f"Notes: {tracked.notes}")
    finally:
        db.close()


@click.command(name="list-tracked")
@click.option("--all", "active_only", flag_value=False, default=True, help="Show all tracked tickers, including inactive")
def list_tracked_cmd(active_only: bool) -> None:
    """List tracked stocks."""
    db = SessionLocal()
    try:
        repository = SqlAlchemyMarketDataRepository(db)
        service = WatchlistService(repository)
        tracked_stocks = service.list_tracked_stocks(active_only=active_only)

        if not tracked_stocks:
            click.echo("No tracked stocks found.")
            return

        for tracked in tracked_stocks:
            click.echo(f"{tracked.ticker} - active={tracked.active} - notes={tracked.notes or 'none'}")
    finally:
        db.close()
