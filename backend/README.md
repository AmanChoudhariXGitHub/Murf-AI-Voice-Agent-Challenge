# VoxPilot Backend

Python voice agent: **Deepgram STT → Groq LLM (Llama 3.3 70B) → Murf Falcon TTS**, orchestrated by LiveKit Agents.

## Quick start

```bash
uv sync
cp .env.example .env.local   # fill in API keys
uv run python src/agent.py download-files
uv run python src/agent.py dev
```

## Structure

```
backend/
├── src/agent.py          # Agent class, function tools, voice pipeline, health server
├── tests/test_agent.py   # 7 LLM-as-judge eval cases (all using Groq)
├── Dockerfile
└── pyproject.toml
```

## LLM configuration

The agent uses Groq. Set `GROQ_MODEL` in `.env.local` to select the model:

| Model | Strengths | Use case |
|---|---|---|
| `openai/gpt-oss-120b` | Best overall quality | **Default (production)** |
| `llama-3.1-70b-versatile` | Strong instruction following | Production alternative |
| `openai/gpt-oss-20b` | Fastest, lowest cost | CI / high-throughput |
| `gemma2-9b-it` | Google instruction-tuned | Alternative |
| `mixtral-8x7b-32768` | Large context window | Long conversations |

For CI, set `GROQ_EVAL_MODEL=openai/gpt-oss-20b` to keep eval runs fast and cheap.

## Agent tools

| Tool | Purpose |
|---|---|
| `get_current_datetime` | Returns current date/time so the agent answers time-sensitive questions accurately |
| `calculate` | Safely evaluates arithmetic expressions (`eval` restricted to digits and `+-*/.() **`) |

## Environment variables

```
LIVEKIT_URL=ws://127.0.0.1:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
GROQ_API_KEY=               # https://console.groq.com/
GROQ_MODEL=openai/gpt-oss-120b
MURF_API_KEY=               # https://murf.ai/api/
DEEPGRAM_API_KEY=           # https://deepgram.com/
```

## Running tests

```bash
uv run pytest -v
```

Tests cover: friendly greeting, no personal-info fabrication, harmful-request refusal, datetime tool invocation, calculator tool invocation, calculator sandbox safety, no-markdown voice output.

## Health check

`GET /health` → `200 {"status":"ok","service":"voxpilot-agent"}` on `$PORT` (default 10000).
