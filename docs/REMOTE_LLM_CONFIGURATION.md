# Remote LLM Configuration

NovelNexus supports three LLM providers for the CrewAI agentic recommendation pipeline:

- **Ollama** (local, default) — no API key required
- **Groq** (remote, free tier) — requires `GROQ_API_KEY`
- **Gemini** (remote, free tier) — requires `GEMINI_API_KEY`

## Quick Start

1. Copy `.env.example` to `.env` and configure your credentials.
2. Set `AI_PROVIDER` to your chosen provider (`ollama`, `groq`, or `gemini`).
3. Install AI dependencies: `pip install -r requirements-ai.txt`
4. Enable agentic discovery: `AGENTIC_DISCOVERY_ENABLED=true`

## Provider Configuration

### Ollama (Local, Default)

No API key required. Make sure Ollama is running locally.

```env
AI_PROVIDER=ollama
AI_OLLAMA_BASE_URL=http://127.0.0.1:11434
AI_OLLAMA_MODEL=llama3.2:latest
```

Pull the model:
```bash
ollama pull llama3.2:latest
```

### Groq (Remote, Free Tier)

Get a free API key from [Groq Console](https://console.groq.com/keys).

```env
AI_PROVIDER=groq
GROQ_API_KEY=your-groq-api-key
AI_GROQ_MODEL=openai/gpt-oss-120b
```

**Free tier limits** (as of Dec 2026):
- 30 requests/minute
- 1,000 requests/day
- 8,000 tokens/minute
- 200,000 tokens/day

### Gemini (Remote, Free Tier)

Get a free API key from [Google AI Studio](https://aistudio.google.com/app/apikey).

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
AI_GEMINI_MODEL=gemini-2.5-flash
```

**Free tier**: Rate limits vary per project. Check AI Studio for your limits.

## Switching Providers

Change `AI_PROVIDER` in `.env` and restart the application. No code changes needed.

```bash
# Switch to Groq
AI_PROVIDER=groq

# Switch to Gemini
AI_PROVIDER=gemini

# Switch back to Ollama
AI_PROVIDER=ollama
```

## Running Tests

All tests run without real API calls (uses mocks/fakes):

```bash
pytest tests/test_llm_provider.py -v
pytest tests/test_agentic_discovery.py -v
pytest tests/ -v
```

## Benchmarking

To compare providers with identical inputs:

1. Ensure all providers are configured in `.env`.
2. Run the same recommendation query against each provider.
3. Measure: execution time, LLM calls, tokens, structured output validity.

**Do not run live benchmarks without explicit authorization.**

## Compatibility Notes

### Structured Outputs

All four tasks use Pydantic structured outputs:
- `ExtractedPreferences` (preference task)
- `CandidateSelection` (discovery task)
- `CandidateEvaluationSet` (evaluation task)
- `RecommendationAnalystOutput` (recommendation task)

All three providers support structured outputs via LiteLLM.

### Tool Calling

The discovery agent uses tools (ChromaDB search + Open Library search).
All three providers support tool calling via LiteLLM.

### Known Limitations

| Provider | Limitation |
|----------|------------|
| Ollama | Requires local model; slower on CPU |
| Groq | Daily token limit (200K) may bind before request limit |
| Gemini | Free-tier rate limits not publicly published; varies per project |

## Privacy Considerations

When using remote providers (Groq, Gemini):
- User preference data is sent to external APIs.
- Gemini free tier: content used to improve Google products.
- Groq: data retention terms should be verified.
- Ollama: all data stays local.

For sensitive deployments, use Ollama or review provider privacy policies.

## Troubleshooting

### "Unsupported AI provider"
Check `AI_PROVIDER` value. Must be `ollama`, `groq`, or `gemini`.

### "requires a non-empty GROQ_API_KEY"
Set `GROQ_API_KEY` in `.env` when using Groq provider.

### "requires a non-empty GEMINI_API_KEY"
Set `GEMINI_API_KEY` in `.env` when using Gemini provider.

### CrewAI timeout with remote providers
Remote providers are typically faster than local Ollama. If timeout persists, check:
- Network connectivity
- Provider rate limits
- Model availability