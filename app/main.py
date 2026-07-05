from fastapi import FastAPI
from app.api.routes import router as stock_router

app = FastAPI(
    title="AI Equity Research Market Data Service",
    description="Modular market data REST API with pluggable providers.",
    version="0.1.0",
)

app.include_router(stock_router)
