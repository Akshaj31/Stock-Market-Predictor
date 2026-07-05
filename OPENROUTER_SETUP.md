# Using OpenRouter for Cost-Effective LLM Analysis

## Why OpenRouter?

OpenRouter provides access to multiple open-source models at fraction of the cost of proprietary APIs:

| Model | Cost (per 1M tokens) | Speed | Quality |
|-------|---------------------|-------|---------|
| Mistral 7B | $0.014 | Fast | Good |
| Llama 2 13B | $0.02 | Medium | Very Good |
| Neural Chat | $0.01 | Very Fast | Good |
| **Gemini (for comparison)** | $0.50 | Medium | Excellent |
| **GPT-3.5 (for comparison)** | $0.50 | Medium | Excellent |

**Estimate: 100 articles/month = ~$0.30 with OpenRouter vs $5+ with Gemini/GPT**

## Setup

### 1. Sign Up for OpenRouter

- Go to https://openrouter.ai/
- Create a free account
- You get $5 free credits to start
- Copy your API key

### 2. Set Environment Variable

```bash
export OPENROUTER_API_KEY='your_api_key_here'
```

Or add to `.env`:
```
OPENROUTER_API_KEY=your_api_key_here
```

### 3. That's It!

The system will automatically use OpenRouter. If the API key isn't set, it falls back to the mock analyzer.

## How to Use

The research service automatically selects the best analyzer:

```python
from app.services.research_service import ResearchService, ResearchRepository
from app.db.session import SessionLocal

with SessionLocal() as db:
    repo = ResearchRepository(db)
    # This will use OpenRouter if OPENROUTER_API_KEY is set
    service = ResearchService(repo)
```

## Switching Models

By default, uses Mistral 7B (fastest, cheapest). To use a different model:

```python
service = ResearchService(
    repo,
    openrouter_model="meta-llama/llama-2-13b-chat-hf"  # More capable
)
```

Available models: https://openrouter.ai/docs/models

## Fallback Order

1. **OpenRouter** (if `OPENROUTER_API_KEY` is set) ← Default
2. **Gemini** (if `GEMINI_API_KEY` is set)
3. **Mock analyzer** (always available, for testing)

## Monitoring Costs

OpenRouter dashboard shows:
- Tokens used per model
- Cost breakdown
- Request history

Free tier is quite generous for personal projects!

## Common Issues

**Q: "OpenRouter API error: 401"**
- Check your API key is correct
- Make sure it's set in environment: `echo $OPENROUTER_API_KEY`

**Q: "Connection timeout"**
- OpenRouter servers might be busy
- The mock analyzer will be used as fallback

**Q: "No free credits"**
- You can pay as you go
- Add a payment method at https://openrouter.ai/settings/billing
