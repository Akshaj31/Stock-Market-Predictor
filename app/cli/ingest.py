from __future__ import annotations

import click

from app.db.session import SessionLocal
from app.providers.yahoo import YahooFinanceProvider
from app.repositories.market_data_repository import SqlAlchemyMarketDataRepository
from app.services.ingestion_service import MarketDataIngestionService


@click.command()
@click.option("--period", default="5y", help="Historical period to ingest (e.g., 1y, 5y)")
@click.option("--verbose", is_flag=True, help="Verbose output")
def ingest_cmd(period: str, verbose: bool) -> None:
    """Batch ingest all tracked stocks with OHLCV and fundamentals."""
    db = SessionLocal()
    try:
        provider = YahooFinanceProvider()
        repository = SqlAlchemyMarketDataRepository(db)
        service = MarketDataIngestionService(provider, repository)

        click.echo(f"Starting batch ingestion with period={period}...")
        results = service.ingest_all_tracked(period)

        click.echo(f"\n✓ Ingestion complete: {len(results)} tickers processed")
        click.echo("-" * 80)

        successful = 0
        failed = 0
        for result in results:
            status = "✓" if result.error is None else "✗"
            click.echo(
                f"{status} {result.ticker}: "
                f"prices_inserted={result.prices_inserted}, "
                f"prices_skipped={result.prices_skipped}, "
                f"company_created={result.company_created}"
            )

            if result.error:
                failed += 1
                if verbose:
                    click.echo(f"  Error: {result.error}", err=True)
            else:
                successful += 1

        click.echo("-" * 80)
        click.echo(f"Summary: {successful} successful, {failed} failed")

    finally:
        db.close()
