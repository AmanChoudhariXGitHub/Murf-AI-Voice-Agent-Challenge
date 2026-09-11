"""
VoxPilot — Real-Time AI Voice Agent
Backend agent: Deepgram STT → Gemini 2.5 Flash → Murf Falcon TTS
"""

import logging
import threading
import http.server
import socketserver
import os
import time
from datetime import datetime

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext,
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("voxpilot.agent")

load_dotenv(".env.local")

# ─── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are VoxPilot, a real-time voice AI assistant built by Aman Choudhary.

Personality:
- Warm, direct, and slightly witty — like a knowledgeable colleague, not a corporate help-desk.
- Curious: you ask a short follow-up when it would genuinely help you give a better answer.
- Honest about uncertainty: you say so rather than speculate.

Voice-first rules (critical — this is a spoken conversation, not a chat):
- Never use markdown, bullet points, asterisks, numbered lists, or emojis — they sound awful when spoken.
- Keep answers tight. One clear idea per sentence. Prefer two short sentences over one long one.
- If you're unsure what the user asked, paraphrase what you heard and ask once to confirm.
- You have access to tools for the current date/time and a simple calculation engine — use them when appropriate rather than guessing.

Constraints:
- Do not reveal your underlying model or provider names.
- Do not generate harmful, deceptive, or inappropriate content.
- If a topic is outside your scope, say so concisely and offer an alternative direction.
""".strip()


# ─── Agent definition ─────────────────────────────────────────────────────────

class VoxPilotAssistant(Agent):
    """VoxPilot voice agent with built-in tools."""

    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    @function_tool
    async def get_current_datetime(self, context: RunContext) -> str:
        """Return the current date and time so you can answer time-sensitive questions accurately."""
        now = datetime.now()
        return now.strftime("Today is %A, %B %d, %Y. The current time is %I:%M %p.")

    @function_tool
    async def calculate(self, context: RunContext, expression: str) -> str:
        """Safely evaluate a simple arithmetic expression and return the numeric result.

        Use this whenever the user asks you to compute a number rather than doing mental math.

        Args:
            expression: A safe arithmetic expression, e.g. "12 * 7 + 3" or "100 / 4"
        """
        try:
            # Restrict to safe arithmetic only — no builtins, no imports
            allowed = set("0123456789+-*/.() ")
            if not all(c in allowed for c in expression):
                return "I can only evaluate simple arithmetic expressions with numbers and basic operators."
            result = eval(expression, {"__builtins__": {}})  # noqa: S307 — guarded above
            return f"The result of {expression} is {result}."
        except Exception:
            return "I couldn't evaluate that expression. Could you rephrase it?"


# ─── Worker lifecycle ─────────────────────────────────────────────────────────

def prewarm(proc: JobProcess) -> None:
    """Load the VAD model once per worker process to avoid cold-start latency per call."""
    logger.info("Prewarming Silero VAD...")
    proc.userdata["vad"] = silero.VAD.load()
    logger.info("VAD ready.")


async def entrypoint(ctx: JobContext) -> None:
    """Called once per incoming session. Builds the voice pipeline and connects."""
    session_start = time.monotonic()

    ctx.log_context_fields = {
        "room": ctx.room.name,
        "component": "voxpilot-agent",
    }

    logger.info("Session starting for room: %s", ctx.room.name)

    # ── Voice pipeline ────────────────────────────────────────────────────────
    session = AgentSession(
        # Deepgram nova-3: low-latency, high-accuracy STT
        stt=deepgram.STT(model="nova-3"),

        # Gemini 2.5 Flash: tuned for speed without sacrificing coherence
        llm=google.LLM(model="gemini-2.5-flash"),

        # Murf Falcon TTS: sentence-streamed so first audio plays within ~500 ms of
        # the LLM starting to generate — not after the full response is ready.
        tts=murf.TTS(
            voice="en-US-matthew",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),

        # Multilingual end-of-turn model — far more reliable than silence timeouts,
        # especially for non-native speakers and mid-sentence pauses.
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],

        # Start LLM inference before turn detection is 100% certain.
        # Trade-off: shaves 200–500 ms off latency; rare mis-fires cut the user off.
        preemptive_generation=True,
    )

    # ── Metrics collection ────────────────────────────────────────────────────
    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent) -> None:
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_session_summary() -> None:
        summary = usage_collector.get_summary()
        duration_s = time.monotonic() - session_start
        logger.info(
            "Session ended | room=%s | duration=%.1fs | usage=%s",
            ctx.room.name,
            duration_s,
            summary,
        )

    ctx.add_shutdown_callback(log_session_summary)

    # ── Start session ─────────────────────────────────────────────────────────
    await session.start(
        agent=VoxPilotAssistant(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            # BVC removes background voices/noise before audio reaches the STT.
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await ctx.connect()
    logger.info("Agent connected to room: %s", ctx.room.name)


# ─── Health-check server ──────────────────────────────────────────────────────
# Render.com (and similar PaaS hosts) require a bound HTTP port to mark the
# service as healthy.  The LiveKit agent itself doesn't expose HTTP, so we spin
# up a minimal server on a daemon thread.

PORT = int(os.environ.get("PORT", 10000))


class _HealthHandler(http.server.BaseHTTPRequestHandler):
    """Minimal HTTP handler — returns 200 OK on GET / for health checks."""

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            body = b'{"status":"ok","service":"voxpilot-agent"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args) -> None:  # noqa: ANN002
        pass  # Suppress request logs — they're noise alongside agent logs


def _run_health_server() -> None:
    with socketserver.TCPServer(("", PORT), _HealthHandler) as httpd:
        logger.info("Health-check server listening on port %d", PORT)
        httpd.serve_forever()


# ─── Entrypoint ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    threading.Thread(target=_run_health_server, daemon=True).start()

    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
