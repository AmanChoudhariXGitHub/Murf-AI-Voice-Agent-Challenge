# VoxPilot Backend

Python voice agent: **Deepgram STT → Gemini 2.5 Flash → Murf Falcon TTS**, orchestrated by LiveKit Agents.

## Quick start

```bash
uv sync
cp .env.example .env.local   # fill in API keys
uv run python src/agent.py download-files
uv run python src/agent.py dev  # dev mode (hot reload)
```

## Structure

```
backend/
├── src/agent.py          # Agent class, function tools, voice pipeline, health server
├── tests/test_agent.py   # 7 LLM-as-judge eval cases
├── Dockerfile
└── pyproject.toml
```

## Agent tools

The agent exposes two `@function_tool` methods the LLM can call during a conversation:

| Tool | Purpose |
|---|---|
| `get_current_datetime` | Returns the current date and time so the agent can answer time-sensitive questions accurately |
| `calculate` | Safely evaluates arithmetic expressions (`eval` restricted to digits and `+-*/.()`) |

## Environment variables

```
LIVEKIT_URL=ws://127.0.0.1:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
GOOGLE_API_KEY=          # Gemini 2.5 Flash
MURF_API_KEY=            # Falcon TTS
DEEPGRAM_API_KEY=        # nova-3 STT
```

## Running tests

```bash
uv run pytest -v
```

Tests cover: greeting personality, grounding (no personal-info fabrication), harmful-request refusal, datetime tool invocation, calculator tool invocation, calculator sandbox safety, and no-markdown voice output.

## Health check

A minimal HTTP handler serves `GET /health → 200 {"status":"ok","service":"voxpilot-agent"}` on `$PORT` (default 10000), satisfying Render.com health checks without requiring a full web framework.

## Deployment

See [Dockerfile](./Dockerfile). Models are pre-downloaded at build time (`download-files`).
