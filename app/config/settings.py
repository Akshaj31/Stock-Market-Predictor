from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Load .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass  # python-dotenv not installed


@dataclass(frozen=True)
class Settings:
    # Application
    app_name: str = os.getenv("MARKET_DATA_APP_NAME", "AI Equity Research Market Data Service")
    api_prefix: str = os.getenv("MARKET_DATA_API_PREFIX", "/stocks")
    default_history_period: str = os.getenv("MARKET_DATA_DEFAULT_HISTORY_PERIOD", "1y")
    
    # Database
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://localhost/equity_research",
    )
    
    # LLM Configuration
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    
    # News Configuration (future)
    finnhub_api_key: str = os.getenv("FINNHUB_API_KEY", "")
    
    # Server Configuration
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
