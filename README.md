# AI Equity Research System — Market Data Service

Lightweight FastAPI market data service for the AI Equity Research System.

## Features

- REST API for stock quote and historical OHLCV data
- Abstract market data provider interface
- Yahoo Finance provider implementation
- Clean, extensible backend architecture

## Run locally

Install dependencies in a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Start the app:

```bash
python -m uvicorn app.main:app --reload
```

Or use the script entrypoint after install:

```bash
market-data-cli ingest --help
```

Then open http://127.0.0.1:8000/docs for OpenAPI docs.

## CLI

Batch ingestion and watchlist management are available from the CLI.

Batch ingest all active tracked stocks:

```bash
python -m app.cli.main ingest --period 5y
```

Track a new ticker:

```bash
python -m app.cli.main track RELIANCE.NS --notes "Indian energy idea"
```

List tracked stocks:

```bash
python -m app.cli.main list-tracked
```

To run via the installed script entrypoint:

```bash
market-data-cli ingest --period 5y
market-data-cli track RELIANCE.NS --notes "Indian energy idea"
market-data-cli list-tracked
```

## Database

The service defaults to a local PostgreSQL database named `equity_research`:

```bash
DATABASE_URL=postgresql+psycopg://localhost/equity_research
```

Run migrations:

```bash
uv run alembic upgrade head
```

## Ingestion

Market data ingestion lives in `MarketDataIngestionService`, not in an API route. This keeps the workflow reusable from future callers such as API endpoints, CLI commands, scheduled jobs, and batch ingestion scripts.

The ingestion path is idempotent: existing historical price rows are skipped, and new rows are inserted. Ingestion results report the company creation status, inserted/skipped price counts, and the fetched date range.

## Research Data Layer

The system now has early support for:

- tracked stocks/watchlists
- point-in-time historical price reads
- forward return calculations for backtest-style evaluation

## Endpoints

- `GET /stocks/{ticker}` — current stock quote
- `GET /stocks/{ticker}/history?period=1y` — historical OHLCV
