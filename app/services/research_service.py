from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional, List, Any, Dict
from sqlalchemy.orm import Session
from app.models.market import NewsArticle, NewsAnalysis, ResearchNote
from app.config.settings import settings
import json

# Try to import Gemini, fall back to mock if not available
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Try to import requests for OpenRouter
try:
    import requests
    OPENROUTER_AVAILABLE = True
except ImportError:
    OPENROUTER_AVAILABLE = False


class ResearchRepository:
    """Data access layer for research entities."""

    def __init__(self, db: Session):
        self.db = db

    def create_news_article(self, **kwargs) -> NewsArticle:
        article = NewsArticle(**kwargs)
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def get_news_articles(self, ticker: Optional[str] = None, days_back: int = 7) -> List[NewsArticle]:
        cutoff = datetime.utcnow() - timedelta(days=days_back)
        query = self.db.query(NewsArticle).filter(NewsArticle.created_at >= cutoff)
        if ticker:
            query = query.filter(NewsArticle.ticker == ticker)
        return query.order_by(NewsArticle.created_at.desc()).all()

    def create_news_analysis(self, article_id: int, **kwargs) -> NewsAnalysis:
        analysis = NewsAnalysis(article_id=article_id, **kwargs)
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def get_news_analyses_for_articles(self, article_ids: List[int]) -> List[NewsAnalysis]:
        return self.db.query(NewsAnalysis).filter(NewsAnalysis.article_id.in_(article_ids)).all()

    def create_research_note(self, **kwargs) -> ResearchNote:
        note = ResearchNote(**kwargs)
        self.db.add(note)
        self.db.commit()
        self.db.refresh(note)
        return note

    def get_latest_research_note(self, ticker: str) -> Optional[ResearchNote]:
        return (
            self.db.query(ResearchNote)
            .filter(ResearchNote.ticker == ticker)
            .order_by(ResearchNote.generated_at.desc())
            .first()
        )


class MockNewsIngestionService:
    """Mock news ingestion for testing (generates fake articles)."""

    @staticmethod
    def get_mock_articles(ticker: str) -> List[Dict[str, Any]]:
        """Generate mock articles for a ticker."""
        mock_data = {
            "AAPL": [
                {
                    "title": "Apple reports record iPhone 16 pre-orders in China",
                    "summary": "Strong demand signals from Asia's largest market",
                    "source": "Bloomberg",
                    "url": "https://bloomberg.com/aapl-1",
                    "published_at": datetime.utcnow() - timedelta(hours=2),
                },
                {
                    "title": "Supply chain delays could impact Q4 delivery",
                    "summary": "Logistics concerns emerge amid rising shipping costs",
                    "source": "Reuters",
                    "url": "https://reuters.com/aapl-1",
                    "published_at": datetime.utcnow() - timedelta(hours=6),
                },
            ],
            "MSFT": [
                {
                    "title": "Microsoft Azure growth accelerates with AI demand",
                    "summary": "Cloud revenue up 30% YoY driven by AI workloads",
                    "source": "TechCrunch",
                    "url": "https://techcrunch.com/msft-1",
                    "published_at": datetime.utcnow() - timedelta(hours=3),
                },
            ],
            "NVDA": [
                {
                    "title": "NVIDIA dominates AI chip market with 90% share",
                    "summary": "Competitors struggle to compete in data center GPUs",
                    "source": "MarketWatch",
                    "url": "https://marketwatch.com/nvda-1",
                    "published_at": datetime.utcnow() - timedelta(hours=4),
                },
            ],
        }
        return mock_data.get(ticker, [])

    def ingest_mock_articles(self, repo: ResearchRepository, ticker: str) -> List[NewsArticle]:
        """Ingest mock articles into the database."""
        articles = []
        for mock_article in self.get_mock_articles(ticker):
            article = repo.create_news_article(
                ticker=ticker,
                title=mock_article["title"],
                summary=mock_article["summary"],
                source=mock_article["source"],
                url=mock_article["url"],
                published_at=mock_article["published_at"],
            )
            articles.append(article)
        return articles


class GeminiLlmAnalyzer:
    """LLM analyzer using Google Gemini API."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize Gemini analyzer. Uses GEMINI_API_KEY env var if key not provided."""
        if not GEMINI_AVAILABLE:
            raise ImportError("google-generativeai not installed. Run: pip install google-generativeai")
        
        key = api_key or settings.gemini_api_key
        if not key:
            raise ValueError("GEMINI_API_KEY not provided and not set in environment")
        
        genai.configure(api_key=key)
        self.model = genai.GenerativeModel("gemini-pro")

    def analyze_article(self, article: NewsArticle) -> Dict[str, Any]:
        """Use Gemini to analyze a news article and extract insights."""
        prompt = f"""Analyze this news article and extract key investment insights.

Title: {article.title}
Summary: {article.summary or ""}
Ticker: {article.ticker or "General market news"}

Return a JSON object with this exact structure (no markdown, pure JSON):
{{
    "summary": "One sentence summary of the key implication",
    "bullish_points": ["point 1", "point 2"],
    "bearish_points": ["point 1", "point 2"],
    "companies_affected": ["{article.ticker or ""}"],
    "confidence": 0.7,
    "topics": ["topic1", "topic2"]
}}

Return ONLY valid JSON, no other text."""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            return result
        except Exception as e:
            print(f"Gemini analysis error: {e}")
            # Fallback to mock analysis
            return self._fallback_analysis(article)

    @staticmethod
    def _fallback_analysis(article: NewsArticle) -> Dict[str, Any]:
        """Fallback to simple keyword-based analysis if Gemini fails."""
        title_lower = article.title.lower()
        bullish = []
        bearish = []
        confidence = 0.5
        
        if any(word in title_lower for word in ["record", "growth", "accelerates", "strong", "demand"]):
            bullish.append("Positive business momentum identified")
            confidence += 0.2
        if any(word in title_lower for word in ["delay", "challenge", "concern", "risk", "decline"]):
            bearish.append("Operational or market challenges noted")
            confidence -= 0.1
        
        return {
            "summary": article.title,
            "bullish_points": bullish,
            "bearish_points": bearish,
            "companies_affected": [article.ticker] if article.ticker else [],
            "confidence": min(1.0, max(0.0, confidence)),
            "topics": ["market", "news"],
        }


class OpenRouterLlmAnalyzer:
    """LLM analyzer using OpenRouter API (supports many open-source models)."""

    def __init__(self, api_key: Optional[str] = None, model: str = "mistralai/mistral-7b-instruct"):
        """Initialize OpenRouter analyzer. Uses OPENROUTER_API_KEY env var if key not provided."""
        if not OPENROUTER_AVAILABLE:
            raise ImportError("requests library not installed. Run: pip install requests")
        
        key = api_key or settings.openrouter_api_key
        if not key:
            raise ValueError("OPENROUTER_API_KEY not provided and not set in environment")
        
        self.api_key = key
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1"

    def analyze_article(self, article: NewsArticle) -> Dict[str, Any]:
        """Use OpenRouter to analyze a news article."""
        prompt = f"""Analyze this news article and extract key investment insights.

Title: {article.title}
Summary: {article.summary or ""}
Ticker: {article.ticker or "General market news"}

Return a JSON object with this exact structure (no markdown, pure JSON):
{{
    "summary": "One sentence summary of the key implication",
    "bullish_points": ["point 1", "point 2"],
    "bearish_points": ["point 1", "point 2"],
    "companies_affected": ["{article.ticker or ""}"],
    "confidence": 0.7,
    "topics": ["topic1", "topic2"]
}}

Return ONLY valid JSON, no other text."""

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://github.com/akshaj/stock-market-predictor",
                    "X-Title": "Stock Market Research",
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": 500,
                },
                timeout=30,
            )
            
            if response.status_code != 200:
                print(f"OpenRouter API error: {response.status_code}")
                return self._fallback_analysis(article)
            
            data = response.json()
            response_text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            result = json.loads(response_text)
            return result
        except Exception as e:
            print(f"OpenRouter analysis error: {e}")
            return self._fallback_analysis(article)

    @staticmethod
    def _fallback_analysis(article: NewsArticle) -> Dict[str, Any]:
        """Fallback to keyword-based analysis if OpenRouter fails."""
        title_lower = article.title.lower()
        bullish = []
        bearish = []
        confidence = 0.5
        
        if any(word in title_lower for word in ["record", "growth", "accelerates", "strong", "demand"]):
            bullish.append("Positive business momentum identified")
            confidence += 0.2
        if any(word in title_lower for word in ["delay", "challenge", "concern", "risk", "decline"]):
            bearish.append("Operational or market challenges noted")
            confidence -= 0.1
        
        return {
            "summary": article.title,
            "bullish_points": bullish,
            "bearish_points": bearish,
            "companies_affected": [article.ticker] if article.ticker else [],
            "confidence": min(1.0, max(0.0, confidence)),
            "topics": ["market", "news"],
        }


class MockLlmAnalyzer:
    """Mock LLM analyzer for testing (generates deterministic analysis)."""

    @staticmethod
    def analyze_article(article: NewsArticle) -> Dict[str, Any]:
        """Generate mock LLM analysis for an article."""
        title_lower = article.title.lower()
        
        bullish = []
        bearish = []
        confidence = 0.5
        
        if "record" in title_lower or "growth" in title_lower or "accelerates" in title_lower:
            bullish.append("Positive business momentum")
            confidence += 0.2
        if "strong" in title_lower or "demand" in title_lower:
            bullish.append("Strong customer demand signals")
            confidence += 0.15
            
        if "delay" in title_lower or "challenge" in title_lower or "concern" in title_lower:
            bearish.append("Operational challenges identified")
            confidence -= 0.1
        if "compete" in title_lower or "dominates" in title_lower:
            bullish.append("Competitive advantage")
            confidence += 0.1
        
        companies = [article.ticker] if article.ticker else []
        if "china" in title_lower:
            companies.append("CHINA_EXPOSURE")
        
        return {
            "summary": article.title,
            "bullish_points": bullish,
            "bearish_points": bearish,
            "companies_affected": companies,
            "confidence": min(1.0, max(0.0, confidence)),
            "topics": ["earnings", "supply-chain"] if "supply" in title_lower else ["market"],
        }


class ResearchService:
    """Service layer for research pipeline."""

    def __init__(
        self,
        repo: ResearchRepository,
        llm_analyzer=None,
        use_openrouter: bool = True,
        use_gemini: bool = False,
        openrouter_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        openrouter_model: str = "mistralai/mistral-7b-instruct",
    ):
        self.repo = repo
        
        # If analyzer provided via dependency injection, use it
        if llm_analyzer is not None:
            self.analyzer = llm_analyzer
            return
        
        self.analyzer = None
        
        # Try OpenRouter first (cheaper)
        if use_openrouter and OPENROUTER_AVAILABLE:
            try:
                self.analyzer = OpenRouterLlmAnalyzer(api_key=openrouter_api_key, model=openrouter_model)
                print(f"Using OpenRouter with {openrouter_model}")
            except Exception as e:
                print(f"OpenRouter initialization failed: {e}")
                self.analyzer = None
        
        # Fallback to Gemini
        if self.analyzer is None and use_gemini and GEMINI_AVAILABLE:
            try:
                self.analyzer = GeminiLlmAnalyzer(api_key=gemini_api_key)
                print("Using Gemini API for analysis")
            except Exception as e:
                print(f"Gemini initialization failed: {e}")
                self.analyzer = None
        
        # Fallback to mock
        if self.analyzer is None:
            self.analyzer = MockLlmAnalyzer()
            if use_openrouter:
                print("OpenRouter unavailable or API key not set. Using mock analyzer.")
            else:
                print("Using mock analyzer.")

    def analyze_and_store_article(self, article: NewsArticle) -> NewsAnalysis:
        """Analyze an article with LLM and store the result."""
        analysis_output = self.analyzer.analyze_article(article)
        
        return self.repo.create_news_analysis(
            article_id=article.id,
            summary=analysis_output.get("summary"),
            bullish_points=json.dumps(analysis_output.get("bullish_points", [])),
            bearish_points=json.dumps(analysis_output.get("bearish_points", [])),
            companies_affected=json.dumps(analysis_output.get("companies_affected", [])),
            confidence=analysis_output.get("confidence"),
            topics=json.dumps(analysis_output.get("topics", [])),
        )

    def generate_research_note(self, ticker: str) -> Optional[ResearchNote]:
        """Generate a consolidated research note for a ticker."""
        articles = self.repo.get_news_articles(ticker=ticker, days_back=7)
        if not articles:
            return None
        
        article_ids = [a.id for a in articles]
        analyses = self.repo.get_news_analyses_for_articles(article_ids)
        
        if not analyses:
            return None
        
        all_bullish = []
        all_bearish = []
        avg_confidence = 0.0
        topics_set = set()
        
        for analysis in analyses:
            try:
                bullish = json.loads(analysis.bullish_points or "[]")
                bearish = json.loads(analysis.bearish_points or "[]")
                topics = json.loads(analysis.topics or "[]")
                all_bullish.extend(bullish)
                all_bearish.extend(bearish)
                topics_set.update(topics)
                if analysis.confidence:
                    avg_confidence += analysis.confidence
            except json.JSONDecodeError:
                pass
        
        avg_confidence = avg_confidence / len(analyses) if analyses else 0.5
        
        all_bullish = list(set(all_bullish))
        all_bearish = list(set(all_bearish))
        
        summary = f"Research consolidation for {ticker} based on {len(articles)} recent articles."
        date_range = f"{articles[-1].created_at.date()} to {articles[0].created_at.date()}"
        
        return self.repo.create_research_note(
            ticker=ticker,
            summary=summary,
            positive_points=json.dumps(all_bullish),
            negative_points=json.dumps(all_bearish),
            observations=json.dumps(list(topics_set)),
            confidence=min(100.0, avg_confidence * 100),
            news_dates_included=date_range,
        )
