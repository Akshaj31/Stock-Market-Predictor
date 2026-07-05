"""Application configuration loader."""

import os
from pathlib import Path

# Try to load .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass  # python-dotenv not installed, just use environment variables


class Config:
    """Application configuration."""
    
    # Database
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://localhost/equity_research"
    )
    
    # LLM Configuration
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    
    # News Configuration (future)
    FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
    
    # Server Configuration
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "8000"))


# Make config accessible throughout the app
config = Config()
