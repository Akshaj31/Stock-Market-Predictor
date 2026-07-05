# LLM Configuration & Setup Guide

This guide covers setting up Language Model (LLM) providers for the AI Equity Research Stock Market Predictor system.

## Overview

The system supports multiple LLM providers for analyzing financial news articles and generating research insights:

- **OpenRouter** (Recommended) - Supports open-source models like Mistral, Llama, Neural Chat
- **Google Gemini** - Google's generative AI API
- **Mock LLM** - Built-in keyword-based fallback for testing

## Configuration

All LLM settings are managed through environment variables in the `.env` file.

### Step 1: Copy the Configuration Template

```bash
cp .env.example .env
```

### Step 2: Choose Your LLM Provider

#### Option A: OpenRouter (Recommended)

**Why OpenRouter?**
- ✅ Cheapest option with free tier ($5 credits)
- ✅ Supports multiple open-source models
- ✅ No vendor lock-in
- ✅ Cost: ~$0.30/month for analyzing 100 articles

**Setup:**

1. Sign up at [https://openrouter.ai/](https://openrouter.ai/)
2. Create an API key in the dashboard
3. Add to `.env`:
   ```
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   OPENROUTER_MODEL=mistralai/mistral-7b-instruct
   ```

**Available Models** (costs vary):
- `mistralai/mistral-7b-instruct` - Recommended (cheap & fast)
- `meta-llama/llama-2-13b-chat-hf` - Better quality, slightly slower
- `jondurbin/neural-chat-7b-v3-1` - Optimized for chat/analysis
- Full list: https://openrouter.ai/models

**Cost Estimate:**
- Mistral 7B: ~$0.014/1M tokens
- ~5,000 tokens per article analysis
- 100 articles ≈ 500K tokens ≈ $0.007 (less than 1 cent!)

#### Option B: Google Gemini

**Why Gemini?**
- ✅ No free tier but generous free quota
- ✅ Excellent model quality
- ✅ Cost: $0.50/1M input tokens

**Setup:**

1. Go to [https://ai.google.dev/](https://ai.google.dev/)
2. Click "Get API Key" 
3. Create a new API key (Free tier includes monthly quota)
4. Add to `.env`:
   ```
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

**Model Details:**
- Uses `gemini-pro` by default (highest available for free tier)
- Input: $0.50/1M tokens
- Output: $1.50/1M tokens
- Free tier: 60 API calls per minute

#### Option C: Mock LLM (Testing Only)

For development/testing without an API key:
- Leave both `OPENROUTER_API_KEY` and `GEMINI_API_KEY` empty
- System will use built-in keyword-based analysis
- ✅ No costs, but limited accuracy

## Configuration File Example

```env
# LLM API Keys (pick ONE or leave both empty for mock)

# OpenRouter Configuration (RECOMMENDED)
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxx
OPENROUTER_MODEL=mistralai/mistral-7b-instruct

# Google Gemini Configuration (ALTERNATIVE)
# GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxx

# Database Configuration
DATABASE_URL=postgresql+psycopg://user:password@localhost/equity_research

# Server Configuration
DEBUG=False
HOST=127.0.0.1
PORT=8000
```

## Usage

### Programmatic Usage

```python
from app.config.settings import settings
from app.services.research_service import (
    GeminiLlmAnalyzer,
    OpenRouterLlmAnalyzer,
    MockLlmAnalyzer
)

# Automatic selection based on .env configuration
# Tries OpenRouter -> Gemini -> Mock

# Or explicitly choose a provider:
if settings.openrouter_api_key:
    analyzer = OpenRouterLlmAnalyzer(model=settings.openrouter_model)
elif settings.gemini_api_key:
    analyzer = GeminiLlmAnalyzer()
else:
    analyzer = MockLlmAnalyzer()

# Analyze an article
analysis = analyzer.analyze_article(news_article_object)
```

### Configuration Settings

All LLM settings are defined in [app/config/settings.py](../app/config/settings.py):

```python
@dataclass(frozen=True)
class Settings:
    # LLM Configuration
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
```

## Testing Your Configuration

### Test Settings Load Correctly

```bash
python -c "from app.config.settings import settings; \
           print(f'App: {settings.app_name}'); \
           print(f'OpenRouter configured: {bool(settings.openrouter_api_key)}'); \
           print(f'Gemini configured: {bool(settings.gemini_api_key)}')"
```

### Test LLM Analyzer Import

```bash
python -c "from app.services.research_service import OpenRouterLlmAnalyzer; \
           analyzer = OpenRouterLlmAnalyzer(); \
           print('✓ OpenRouter analyzer initialized')"
```

### Test with Mock Data

```python
from app.services.research_service import MockLlmAnalyzer
from app.models.market import NewsArticle

# Create a test article
article = NewsArticle(
    title="Apple Reports Record iPhone Sales",
    summary="Strong Q4 performance",
    ticker="AAPL",
    source="Bloomberg"
)

analyzer = MockLlmAnalyzer()
analysis = analyzer.analyze_article(article)
print(analysis)
```

## Troubleshooting

### "OPENROUTER_API_KEY not provided and not set in environment"

**Solution:** 
1. Ensure `.env` file exists in project root
2. Check that `OPENROUTER_API_KEY=` is set
3. Restart your Python process (environment variables are loaded at import time)

### "google.generativeai not installed"

**Solution:**
```bash
pip install google-generativeai
```

### "requests library not installed"

**Solution:**
```bash
pip install requests
```

### API Rate Limits Exceeded

**OpenRouter:**
- Free tier: No hard limits, but may be throttled if usage is very high
- Solution: Purchase credits at https://openrouter.ai/

**Gemini:**
- Free tier: 60 requests per minute
- Solution: Add billing to account for higher limits

### Authentication Errors from API

1. **Check API key validity:**
   - Visit the provider's dashboard
   - Verify the key is active and not revoked
   - Try generating a new key

2. **Check environment loading:**
   ```bash
   python -c "import os; print('API Key:', os.getenv('OPENROUTER_API_KEY'))"
   ```

3. **Check .env location:**
   - File must be in project root: `Stock Market Predictor/.env`
   - Not in a subdirectory

## Performance Considerations

### Model Selection (OpenRouter)

| Model | Speed | Quality | Cost | Best For |
|-------|-------|---------|------|----------|
| Mistral 7B | Fast | Good | $$ | Default choice |
| Llama 2 13B | Medium | Very Good | $$$ | Better analysis |
| Neural Chat 7B | Fast | Good | $$ | Chat-optimized |
| Mistral Large | Slow | Excellent | $$$$ | Complex reasoning |

### Caching Recommendations

To reduce API calls:
1. Cache article analyses for 24-48 hours
2. Batch similar articles for one analysis
3. Use mock analyzer for development/testing

## Cost Estimates

### Typical Usage Patterns

| Scenario | Articles/Day | Tokens/Article | Monthly Cost |
|----------|-------------|-----------------|--------------|
| Light (5 tickers) | 10 | 5,000 | ~$0.02 |
| Moderate (20 tickers) | 50 | 5,000 | ~$0.10 |
| Heavy (100 tickers) | 200 | 5,000 | ~$0.40 |

*Based on OpenRouter Mistral 7B rates*

## Advanced Configuration

### Custom Model Parameters (OpenRouter)

```python
from app.services.research_service import OpenRouterLlmAnalyzer

analyzer = OpenRouterLlmAnalyzer(
    api_key="your_key_here",
    model="meta-llama/llama-2-13b-chat-hf"  # Use Llama instead
)
```

### Fallback Chain

The system automatically tries providers in this order:
1. OpenRouter (if `OPENROUTER_API_KEY` set)
2. Gemini (if `GEMINI_API_KEY` set)
3. Mock LLM (always available)

### Custom System Prompts

Edit `app/services/research_service.py` to modify the analysis prompt in `OpenRouterLlmAnalyzer.analyze_article()` or `GeminiLlmAnalyzer.analyze_article()`.

## Security Best Practices

⚠️ **Never commit your `.env` file to version control!**

1. `.env` is in `.gitignore` by default
2. Use `.env.example` to share configuration structure
3. Keep API keys secure:
   - Don't share in logs or error messages
   - Rotate keys periodically
   - Use separate keys for dev/prod

## Support & Resources

- OpenRouter Docs: https://openrouter.ai/docs
- Google Gemini Docs: https://ai.google.dev/docs
- Model Cards: https://openrouter.ai/models
- API Rate Limits: Check provider dashboard

## Next Steps

1. Choose and configure your LLM provider
2. Test the configuration with the commands above
3. Start the application
4. Monitor the first few API calls to verify everything works

For more information on the research service architecture, see [docs/ARCHITECTURE.md](./ARCHITECTURE.md).
