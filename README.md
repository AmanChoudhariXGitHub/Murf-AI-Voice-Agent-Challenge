# VoxPilot — Real-Time AI Voice Agent

VoxPilot holds natural, bidirectional spoken conversations with a user in the browser — no push-to-talk, no perceptible round-trip delay.

**Live demo:** https://vox-pilot-r8aotbr53-aman-choudharis-projects-0f1050b2.vercel.app/  
**Architecture & interview Q&A:** [INTERVIEW.md](./INTERVIEW.md)  
**GitHub:** https://github.com/amanchoudhari09/VoxPilot

---

## The engineering problem

Voice AI isn't "call an LLM and read the answer back." Every stage — speech recognition, reasoning, synthesis — adds latency, and stacking them naively means the user waits seconds for something that should feel instant. VoxPilot's engineering focus was closing that gap:

| Technique | What it does | Latency saved |
|---|---|---|
| **Preemptive generation** | LLM starts generating before turn detection is 100% certain the user has finished | ~200–500 ms |
| **Sentence-streamed TTS** | First audio chunk plays after the *first sentence* is ready, not the full response | ~500 ms to first audio |
| **Context-aware turn detection** | Multilingual ML model decides end-of-turn — not a silence timer | Fewer mis-fires |
| **Prewarmed VAD** | Silero VAD loads once per worker process, not per call | Cold-start eliminated |
| **Pre-connect audio buffer** | Microphone capture begins before WebRTC connection finishes | First words preserved |

## Architecture

```
Browser (Next.js 15 + LiveKit JS SDK)
       │  WebRTC (audio)
       ▼
  LiveKit Server  ─── SFU media routing ───
       │  WebRTC
       ▼
  Python Agent Worker
  ├── Deepgram nova-3      (STT)
  ├── Gemini 2.5 Flash     (LLM)
  ├── Murf Falcon TTS      (TTS, sentence-streamed)
  ├── Silero VAD           (voice activity detection, prewarmed)
  ├── MultilingualModel    (end-of-turn detection)
  └── BVC                  (background voice cancellation)
```

Authentication is short-lived and server-side: the Next.js API route generates a 15-minute JWT scoped to one room per session — API keys never reach the browser.

The agent also exposes two tools the LLM can call during a conversation: **get_current_datetime** and **calculate** (sandboxed arithmetic eval).

## Tech stack

**Backend:** Python 3.12 · LiveKit Agents · Deepgram · Google Gemini · Murf Falcon · Silero VAD · Docker · pytest with LLM-as-judge evaluation

**Frontend:** Next.js 15 (App Router) · TypeScript · LiveKit JS SDK · Tailwind CSS v4 · Radix UI · Motion

## Notable engineering decisions

Full reasoning and trade-offs for each decision are in [INTERVIEW.md § Key Design Decisions](./INTERVIEW.md#9-key-design-decisions--trade-offs).

- **LLM-as-judge testing** over exact string matching — evaluates response *intent*, resilient to model updates. Seven test cases cover personality, grounding, safety, tool invocation, and voice-first output constraints (no markdown in spoken responses).
- **Proper health-check handler** — a minimal `BaseHTTPRequestHandler` serving `GET /health → 200 OK` on a daemon thread satisfies Render.com's health checks without restructuring the agent process. Suppresses noisy request logs.
- **Structured logging** — every session logs room name, duration, and token usage on shutdown, with ISO-8601 timestamps.
- **Docker layer caching** — `pyproject.toml` + `uv.lock` are copied and installed before app source, so code changes don't invalidate the dependency layer.

## Running locally

### Prerequisites

- Python 3.10+ with [uv](https://docs.astral.sh/uv/)
- Node.js 18+ with pnpm
- [LiveKit Server](https://docs.livekit.io/home/self-hosting/local/) (`brew install livekit`)

### Setup

```bash
git clone https://github.com/amanchoudhari09/VoxPilot.git
cd VoxPilot

# Backend
cd backend
uv sync
cp .env.example .env.local
# Add: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET,
#      MURF_API_KEY, GOOGLE_API_KEY, DEEPGRAM_API_KEY
uv run python src/agent.py download-files

# Frontend
cd ../frontend
pnpm install
cp .env.example .env.local  # same LiveKit credentials
```

### Run

```bash
# All-in-one (starts livekit-server + agent + frontend)
./start_app.sh

# Or individually
livekit-server --dev                          # terminal 1
cd backend && uv run python src/agent.py dev  # terminal 2
cd frontend && pnpm dev                        # terminal 3
```

Open http://localhost:3000.

### Tests

```bash
cd backend
uv run pytest -v
```

Seven test cases: greeting personality, no-fabrication grounding, harmful-request refusal, datetime tool invocation, calculator tool invocation, calculator sandboxing, no-markdown voice output.

## Project structure

```
VoxPilot/
├── backend/
│   ├── src/agent.py          # Agent, tools, voice pipeline, health server
│   ├── tests/test_agent.py   # LLM-as-judge evaluation suite (7 cases)
│   ├── Dockerfile            # Multi-stage, non-root, model pre-download
│   └── pyproject.toml        # voxpilot-agent package
├── frontend/
│   ├── app/                  # Next.js App Router
│   │   ├── (app)/page.tsx    # Main page
│   │   └── api/connection-details/route.ts  # JWT token endpoint
│   ├── components/
│   │   ├── app/              # Welcome screen, session view, transcript
│   │   └── livekit/          # Control bar, toggles, chat entry
│   ├── hooks/                # useRoom, useChatMessages, useConnectionTimeout
│   └── styles/globals.css    # VoxPilot design tokens (indigo palette)
├── INTERVIEW.md              # Full architecture write-up and Q&A
└── start_app.sh              # One-command local dev startup
```

## Acknowledgements

Built on LiveKit's [agent-starter-python](https://github.com/livekit-examples/agent-starter-python) and [agent-starter-react](https://github.com/livekit-examples/agent-starter-react) as part of the Murf.ai AI Voice Agents Challenge. The Murf Falcon TTS integration, voice pipeline tuning (preemptive generation, sentence tokenisation, prewarmed VAD), tool additions, test suite expansion, and frontend identity are my own work.

## License

MIT — see [LICENSE](./LICENSE).
