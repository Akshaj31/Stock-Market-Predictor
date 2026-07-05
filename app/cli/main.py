from __future__ import annotations

import click

from app.cli.ingest import ingest_cmd
from app.cli.watchlist import list_tracked_cmd, track_cmd


@click.group()
def cli() -> None:
    """AI Equity Research Market Data CLI."""
    pass


cli.add_command(ingest_cmd, name="ingest")
cli.add_command(track_cmd, name="track")
cli.add_command(list_tracked_cmd, name="list-tracked")

if __name__ == "__main__":
    cli()
