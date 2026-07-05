from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime

from app.config.settings import settings
from app.db.session import get_db
from app.exceptions import InvalidTickerError, ProviderError
from app.feature_engineering.feature_service import FeatureEngineeringService
from app.providers.base import MarketDataProvider
from app.providers.yahoo import YahooFinanceProvider
from app.repositories.market_data_repository import SqlAlchemyMarketDataRepository
from app.schemas.feature import FeatureGenerationResult, StockFeatureRead
from app.schemas.history import HistoricalQuote
from app.schemas.stock import StockQuote
from app.services.market_data_service import MarketDataService
from app.backtesting.engine import BacktestEngine, BacktestResult
from app.backtesting.strategies.rsi_strategy import RsiStrategy
from app.services.research_service import (
    ResearchService,
    ResearchRepository,
    MockNewsIngestionService,
    OpenRouterLlmAnalyzer,
    GeminiLlmAnalyzer,
    MockLlmAnalyzer,
)

router = APIRouter(prefix=settings.api_prefix, tags=["stocks"])


def get_market_data_provider() -> MarketDataProvider:
    return YahooFinanceProvider()


def get_market_data_service(
    provider: MarketDataProvider = Depends(get_market_data_provider),
) -> MarketDataService:
    return MarketDataService(provider)


def get_market_data_repository(db: Session = Depends(get_db)) -> SqlAlchemyMarketDataRepository:
    return SqlAlchemyMarketDataRepository(db)


def get_research_repository(db: Session = Depends(get_db)) -> ResearchRepository:
    return ResearchRepository(db)


def get_llm_analyzer():
    """Get the configured LLM analyzer based on .env settings."""
    if settings.openrouter_api_key:
        return OpenRouterLlmAnalyzer(
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model
        )
    elif settings.gemini_api_key:
        return GeminiLlmAnalyzer(api_key=settings.gemini_api_key)
    else:
        return MockLlmAnalyzer()


def get_research_service(
    repo: ResearchRepository = Depends(get_research_repository),
    llm: object = Depends(get_llm_analyzer),
) -> ResearchService:
    return ResearchService(repo, llm)


def get_feature_engineering_service(
    repository: SqlAlchemyMarketDataRepository = Depends(get_market_data_repository),
) -> FeatureEngineeringService:
    return FeatureEngineeringService(repository)


@router.post("/watchlist/features", response_model=list[FeatureGenerationResult])
async def generate_watchlist_features(
    service: FeatureEngineeringService = Depends(get_feature_engineering_service),
) -> list[FeatureGenerationResult]:
    try:
        return service.generate_features_for_tracked()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

@router.get("/{ticker}/features", response_model=list[StockFeatureRead])
async def get_stock_features(
    ticker: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    repository: SqlAlchemyMarketDataRepository = Depends(get_market_data_repository),
) -> list[StockFeatureRead]:
    try:
        features = repository.get_features_for_ticker(ticker, limit=limit, offset=offset)
        if not features:
            raise InvalidTickerError(f"Ticker '{ticker}' has no computed features")
        return features
    except InvalidTickerError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

@router.get("/{ticker}", response_model=StockQuote)
async def get_stock_quote(
    ticker: str,
    service: MarketDataService = Depends(get_market_data_service),
) -> StockQuote:
    try:
        return service.fetch_quote(ticker)
    except InvalidTickerError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/{ticker}/history", response_model=list[HistoricalQuote])
async def get_stock_history(
    ticker: str,
    period: str = Query(settings.default_history_period, min_length=1),
    service: MarketDataService = Depends(get_market_data_service),
) -> list[HistoricalQuote]:
    try:
        return service.fetch_history(ticker, period)
    except InvalidTickerError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/{ticker}/features", response_model=FeatureGenerationResult)
async def generate_stock_features(
    ticker: str,
    service: FeatureEngineeringService = Depends(get_feature_engineering_service),
) -> FeatureGenerationResult:
    try:
        return service.generate_features_for_ticker(ticker)
    except InvalidTickerError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/backtest/{ticker}")
async def run_backtest(
    ticker: str,
    strategy: str = Query("rsi"),
    start: str | None = Query(None),
    end: str | None = Query(None),
    repository: SqlAlchemyMarketDataRepository = Depends(get_market_data_repository),
) -> dict:
    try:
        engine = BacktestEngine(repository)
        if strategy == "rsi":
            strat = RsiStrategy()
        else:
            raise HTTPException(status_code=400, detail="Unknown strategy")

        result = engine.run(ticker, strat, start_date=start, end_date=end)
        return {
            "ticker": result.ticker,
            "start_date": result.start_date,
            "end_date": result.end_date,
            "metrics": result.metrics,
            "trades": [t.__dict__ for t in result.trades],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# ============================================================================
# RESEARCH API ENDPOINTS
# ============================================================================


@router.get("/{ticker}/research")
async def get_research_note(
    ticker: str,
    service: ResearchService = Depends(get_research_service),
) -> dict:
    """Get the latest research note for a ticker."""
    try:
        note = service.get_latest_research_note(ticker)
        if not note:
            raise HTTPException(
                status_code=404,
                detail=f"No research note found for {ticker}"
            )
        return {
            "ticker": note.ticker,
            "generated_at": note.generated_at.isoformat() if note.generated_at else None,
            "summary": note.summary,
            "analysis": note.analysis,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/{ticker}/analyze")
async def analyze_ticker_news(
    ticker: str,
    service: ResearchService = Depends(get_research_service),
) -> dict:
    """Trigger news ingestion and LLM analysis for a ticker."""
    try:
        # Get mock articles (in production, would use real news API)
        articles_data = MockNewsIngestionService.get_mock_articles(ticker)
        
        if not articles_data:
            raise HTTPException(
                status_code=404,
                detail=f"No news articles found for {ticker}"
            )
        
        # Ingest articles and analyze
        analyses = service.ingest_and_analyze_articles(ticker, articles_data)
        
        # Generate research note
        note = service.generate_research_note(ticker)
        
        return {
            "ticker": ticker,
            "articles_analyzed": len(analyses),
            "research_generated": note is not None,
            "summary": note.summary if note else None,
            "analysis_count": len(analyses),
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/{ticker}/articles")
async def get_analyzed_articles(
    ticker: str,
    days_back: int = Query(7, ge=1, le=365),
    service: ResearchService = Depends(get_research_service),
) -> dict:
    """Get recent news articles and their analyses for a ticker."""
    try:
        articles = service.get_articles_with_analyses(ticker, days_back)
        
        return {
            "ticker": ticker,
            "articles_count": len(articles),
            "articles": [
                {
                    "title": article["title"],
                    "summary": article.get("summary"),
                    "source": article.get("source"),
                    "published_at": article.get("published_at"),
                    "analysis": article.get("analysis"),
                }
                for article in articles
            ],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/research/analyze-all")
async def analyze_all_stocks(
    service: ResearchService = Depends(get_research_service),
) -> dict:
    """Run research analysis on all tracked stocks (demo uses AAPL, MSFT, GOOGL)."""
    try:
        tickers = ["AAPL", "MSFT", "GOOGL"]
        results = {}
        
        for ticker in tickers:
            try:
                articles_data = MockNewsIngestionService.get_mock_articles(ticker)
                if articles_data:
                    analyses = service.ingest_and_analyze_articles(ticker, articles_data)
                    note = service.generate_research_note(ticker)
                    results[ticker] = {
                        "status": "success",
                        "articles_analyzed": len(analyses),
                        "note_generated": note is not None,
                    }
                else:
                    results[ticker] = {
                        "status": "no_articles",
                    }
            except Exception as e:
                results[ticker] = {
                    "status": "error",
                    "error": str(e),
                }
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "tickers_processed": len([r for r in results.values() if r["status"] == "success"]),
            "results": results,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
