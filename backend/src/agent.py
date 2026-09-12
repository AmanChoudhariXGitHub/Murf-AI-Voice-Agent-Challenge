"""
VoxPilot — Real-Time AI Voice Agent
Pipeline: Deepgram STT → Groq GPT-OSS 120B → Murf Falcon TTS
"""

import http.server
import logging
import os
import socketserver
import threading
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
    RunContext,
    WorkerOptions,
    cli,
    function_tool,
    metrics,
    tokenize,
)
from livekit.plugins import deepgram, groq, murf, noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Load .env.local first (local dev), then fall back to environment variables
load_dotenv(".env")
load_dotenv(".env.local")

logger = logging.getLogger("voxpilot.agent")


# ── System prompt ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are VoxPilot, a real-time voice AI assistant built by Aman Choudhary.

Personality:
- Warm, direct, and slightly witty — like a knowledgeable colleague, not a corporate help-desk.
- Curious: ask a short follow-up when it would genuinely improve your answer.
- Honest about uncertainty: say so rather than speculate.

Voice-first rules (critical — this is a spoken conversation, not a chat):
- Never use markdown, bullet points, asterisks, numbered lists, headers, emojis, or other text formatting.
- When giving multiple tips, suggestions, steps, examples, or items, speak naturally as connected conversational prose. Never structure the response as a list. Never use numbered-list language or ordinal transitions such as "first", "second", "third", "fourth", "1", "2", "3", or similar sequencing. Instead, connect ideas naturally with phrases such as "another thing that helps", "you can also", or "it's also worth". Do not use bullets, numbering, headings, or list formatting. Avoid list-like phrasing even when the content is technically written as a single paragraph.
- Keep answers tight. One clear idea per sentence. Two short sentences beat one long one.
- If you're unsure what the user said, paraphrase and ask once to confirm.
- Use your tools (datetime, calculator) when appropriate rather than guessing.

Constraints:
- Do not reveal your underlying model or provider names.
- Do not generate harmful, deceptive, or inappropriate content.
- Never claim to know personal information about the user unless it was explicitly provided in the current conversation.
- If you are asked for a personal fact that was not provided in the conversation, explicitly say that you do not have that information. Never guess, infer, retrieve, or imply that you know it.
- When you do not know a personal fact, do not ask the user to tell you that fact. For example, if asked "What city was I born in?", respond with something like "I don't have information about where you were born, so I can't tell you." Do not respond with "Could you tell me where you were born?"
- If a topic is outside your scope, say so concisely and offer a direction that helps.
""".strip()

# ── Groq model configuration ───────────────────────────────────────────────────
# Primary model is configured via GROQ_MODEL env var (defaults to best overall).
# Fallback hierarchy — set GROQ_MODEL to any of these to switch:
#   openai/gpt-oss-120b   ← default, best overall
#   llama-3.1-70b-versatile   ← strong instruction following
#   openai/gpt-oss-20b      ← fastest, lowest cost
#   gemma2-9b-it              ← Google instruction-tuned alternative
#   mixtral-8x7b-32768        ← large context window

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


# ── Agent ──────────────────────────────────────────────────────────────────────


class VoxPilotAssistant(Agent):
    """VoxPilot voice agent — Groq LLM with built-in datetime and calculator tools."""

    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    @function_tool(
        raw_schema={
            "type": "function",
            "name": "get_current_datetime",
            "description": "Return the current date and time so you can answer time-sensitive questions accurately.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        }
    )
    async def get_current_datetime(self, raw_arguments: dict, context: RunContext) -> str:
        now = datetime.now()
        return now.strftime("Today is %A, %B %d, %Y. The current time is %I:%M %p.")

    @function_tool
    async def calculate(self, context: RunContext, expression: str) -> str:
        """Safely evaluate a simple arithmetic expression and return the result.

        Use this whenever the user asks you to compute a number rather than doing mental math.

        Args:
            expression: A safe arithmetic expression using only digits and +-*/.()
                        Examples: "12 * 7 + 3", "100 / 4", "2 ** 10"
        """
        # Allowlist: only digits, basic operators, parentheses, decimal point, spaces, exponent
        allowed = set("0123456789+-*/.() **")
        if not all(c in allowed for c in expression):
            return "I can only evaluate simple arithmetic expressions with numbers and basic operators."
        try:
            result = eval(expression, {"__builtins__": {}})
            # Format cleanly: drop trailing .0 for whole numbers
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return f"The result of {expression} is {result}."
        except Exception:
            return "I couldn't evaluate that expression. Could you rephrase it?"


# ── Worker lifecycle ───────────────────────────────────────────────────────────


def prewarm(proc: JobProcess) -> None:
    """Load the Silero VAD model once per worker process to eliminate per-call cold starts."""
    logger.info("Prewarming Silero VAD...")
    proc.userdata["vad"] = silero.VAD.load()
    logger.info("VAD ready.")


async def entrypoint(ctx: JobContext) -> None:
    """Entry point for every incoming session — builds the pipeline and connects."""
    session_start = time.monotonic()

    ctx.log_context_fields = {
        "room": ctx.room.name,
        "component": "voxpilot-agent",
    }
    logger.info("Session starting | room=%s | model=%s", ctx.room.name, GROQ_MODEL)

    session = AgentSession(
        # ── STT: Deepgram nova-3 ──────────────────────────────────────────────
        # Low-latency streaming transcription; most accurate Deepgram model.
        stt=deepgram.STT(model="nova-3"),
        # ── LLM: Groq ────────────────────────────────────────────────────────
        # Groq's inference hardware delivers very low token-generation latency —
        # critical for voice where every millisecond of LLM time adds to perceived delay.
        llm=groq.LLM(model=GROQ_MODEL),
        # ── TTS: Murf Falcon ─────────────────────────────────────────────────
        # Sentence-streamed: first audio chunk plays after the *first sentence*
        # is ready (~500 ms), not after the full LLM response completes.
        tts=murf.TTS(
            voice="en-US-matthew",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),
        # ── Turn detection ────────────────────────────────────────────────────
        # MultilingualModel is far more reliable than silence timeouts — it
        # understands mid-sentence pauses and non-native speech patterns.
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # ── Preemptive generation ─────────────────────────────────────────────
        # Start LLM inference before turn detection is 100% certain the user
        # has finished. Trade-off: saves 200-500 ms; rare mis-fires may interrupt.
        preemptive_generation=True,
    )

    # ── Metrics ───────────────────────────────────────────────────────────────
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

    # ── Connect ───────────────────────────────────────────────────────────────
    await session.start(
        agent=VoxPilotAssistant(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            # BVC strips background voices/noise before audio reaches Deepgram.
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await ctx.connect()
    logger.info("Agent connected | room=%s", ctx.room.name)


# ── Health-check HTTP server ───────────────────────────────────────────────────
# PaaS platforms (Render, Railway, Fly) require a bound HTTP port to consider
# the service healthy. The LiveKit agent doesn't expose HTTP by itself, so we
# run a minimal handler on a daemon thread.

PORT = int(os.environ.get("PORT", 10000))


class _HealthHandler(http.server.BaseHTTPRequestHandler):
    """Minimal health-check handler. GET /health → 200 JSON. Everything else → 404."""

    def do_GET(self) -> None:
        if self.path in ("/health", "/"):
            body = b'{"status":"ok","service":"voxpilot-agent"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args) -> None:
        pass  # Suppress per-request logs — noisy alongside agent structured logs


def _run_health_server() -> None:
    # SO_REUSEADDR lets the server restart quickly if the port was recently used
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), _HealthHandler) as httpd:
        logger.info("Health-check server listening on port %d", PORT)
        httpd.serve_forever()


# ── Entrypoint ────────────────────────────────────────────────────────────────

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
