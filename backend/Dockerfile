# syntax=docker/dockerfile:1
# VoxPilot backend — Deepgram STT → Groq GPT-OSS 120B → Murf Falcon TTS

ARG PYTHON_VERSION=3.12
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim AS base

# ── Labels ────────────────────────────────────────────────────────────────────
LABEL org.opencontainers.image.title="VoxPilot Agent"
LABEL org.opencontainers.image.description="Real-time AI voice agent: Deepgram STT → Groq GPT-OSS 120B → Murf Falcon TTS"
LABEL org.opencontainers.image.source="https://github.com/amanchoudhari09/VoxPilot"

# ── System ────────────────────────────────────────────────────────────────────
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Non-root user (security best practice)
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

# Build dependencies for native Python extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Dependencies (cached separately from app code) ────────────────────────────
# Copy manifest files first so this layer is only invalidated when deps change.
COPY pyproject.toml uv.lock ./
RUN mkdir -p src
RUN uv sync --locked --no-dev

# ── Application code ──────────────────────────────────────────────────────────
COPY . .
RUN chown -R appuser:appuser /app
USER appuser

# Pre-download VAD and turn-detector models at build time.
# Avoids runtime downloads and the network dependency they create.
RUN uv run src/agent.py download-files

# ── Health check ──────────────────────────────────────────────────────────────
# Docker (and Render.com) will call GET /health every 30 s.
# The agent exposes this endpoint on $PORT via its background health server.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT:-10000}/health')"

# ── Runtime ───────────────────────────────────────────────────────────────────
CMD ["uv", "run", "src/agent.py", "start"]
