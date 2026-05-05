"""
IoTGuard Backend — services/llm_agents.py
==========================================
Two-Brain LLM Orchestration Layer
-----------------------------------
Implements the "Attacker / Defender" dual-agent security analysis pipeline.

Architecture Overview
---------------------
The pipeline runs TWO separate Ollama inference passes against a single device's
scan data:

  ┌───────────────────────────────────────────────────────┐
  │  Device Context (IP, OS, open ports, anomaly score)   │
  └───────────────────────┬───────────────────────────────┘
                          │
              ┌───────────▼───────────┐
              │   ATTACKER AGENT      │  model: qwen2.5-coder:7b-instruct-q4_0
              │   Role: red-team      │  keep_alive=0  ← unloads from VRAM
              │   Generates: exploit  │  immediately after generation
              │   chain narrative     │
              └───────────┬───────────┘
                          │  attacker_output (str)
              ┌───────────▼───────────┐
              │   DEFENDER AGENT      │  model: qwen2.5:3b
              │   Role: blue-team     │  keep_alive=0  ← unloads from VRAM
              │   Generates: hardening│
              │   recommendations     │
              └───────────────────────┘

CRITICAL — VRAM Safety (RTX 3050 Ti, 4 GB VRAM)
-------------------------------------------------
`keep_alive=0` is passed in EVERY Ollama API call.  This instructs Ollama to
unload the model from GPU memory immediately after the completion finishes,
rather than keeping it resident for the default 5-minute cooldown window.

Without this parameter, the second model would fail to load because the first
model is still occupying VRAM, resulting in an OOM / CUDA out-of-memory error.

Sequential (not concurrent) execution is therefore intentional and required by
the hardware constraints.  Do NOT convert these calls to `asyncio.gather`.

Retry / Circuit-Breaker
------------------------
A lightweight retry wrapper (`_call_ollama_with_retry`) catches transient
connection errors (Ollama not running, model still loading) and retries up to
`MAX_RETRIES` times with exponential back-off before re-raising.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import httpx

from core.config import settings

if TYPE_CHECKING:
    # Avoid circular import at runtime; only imported for type hints
    from models import Device

logger = logging.getLogger("iotguard.llm_agents")

# ── Constants ──────────────────────────────────────────────────────────────────

#: Maximum number of retry attempts for a single Ollama API call
MAX_RETRIES: int = 3

#: Initial back-off delay in seconds (doubles on each retry)
BACKOFF_BASE: float = 2.0

#: Hard cap on a single LLM response (tokens). Keep low for the 3b model.
MAX_TOKENS: int = 1024

#: Ollama temperature — low value gives deterministic, factual output
TEMPERATURE: float = 0.3

#: HTTP timeout for the Ollama endpoint (seconds)
#: Large models can take 30-60 s to generate on modest hardware.
HTTP_TIMEOUT: float = 120.0


# ═══════════════════════════════════════════════════════════════════════════════
#  Prompt Templates
# ═══════════════════════════════════════════════════════════════════════════════

def _build_attacker_prompt(device_context: str) -> str:
    """
    Constructs the system + user prompt for the Attacker (red-team) agent.

    The model is told to act as a senior penetration tester and produce a
    structured, readable Markdown report with an executive summary and
    clear attack-phase sections.

    Args:
        device_context: A formatted string summarising the device under analysis.

    Returns:
        A single string formatted for Ollama's /api/generate endpoint.
    """
    system = (
        "You are an elite red-team penetration tester with 15 years of experience "
        "in IoT security assessments. Your role is to analyse device telemetry and "
        "produce a REALISTIC, technically precise attack chain report. "
        "Write your output in clean Markdown format. No disclaimers."
    )

    user = (
        f"Analyse the following IoT device and generate a detailed attack chain report.\n\n"
        f"{device_context}\n\n"
        f"Use the EXACT structure below (Markdown format):\n\n"
        f"### Executive Summary\n"
        f"A 2-3 sentence overview of the overall risk posture of this device.\n\n"
        f"### Phase 1 — Reconnaissance\n"
        f"- **Technique:** describe the recon method\n"
        f"- **Tools:** specific tools used (e.g. Shodan, nmap scripts)\n"
        f"- **Finding:** what was discovered\n\n"
        f"### Phase 2 — Initial Access\n"
        f"- **Attack Vector:** how the attacker gains entry\n"
        f"- **CVE Reference:** if applicable\n"
        f"- **Exploit Details:** step-by-step exploitation\n\n"
        f"### Phase 3 — Exploitation\n"
        f"- **Payload:** what is deployed\n"
        f"- **Impact:** what the attacker achieves\n\n"
        f"### Phase 4 — Lateral Movement & Persistence\n"
        f"- **Pivot Strategy:** how the attacker spreads\n"
        f"- **Persistence Mechanism:** how access is maintained\n\n"
        f"### Phase 5 — Impact Assessment\n"
        f"- **Data at Risk:** what sensitive data could be exfiltrated\n"
        f"- **Blast Radius:** how many other devices/systems could be affected\n\n"
        f"### Risk Rating\n"
        f"State the overall risk as: **CRITICAL**, **HIGH**, **MEDIUM**, or **LOW** with a one-line justification.\n\n"
        f"Be technically precise. Reference specific CVEs, tools (e.g. Metasploit "
        f"modules, Shodan dorks, nmap scripts), and default credential databases "
        f"where relevant."
    )

    return f"<|system|>\n{system}\n<|user|>\n{user}\n<|assistant|>\n"


def _build_defender_prompt(device_context: str, attacker_output: str) -> str:
    """
    Constructs the system + user prompt for the Defender (blue-team) agent.

    The Defender receives BOTH the original device context AND the Attacker's
    output, simulating a real purple-team review where defenders directly
    counter the red team's findings.

    Args:
        device_context:  Formatted device summary (same as passed to attacker).
        attacker_output: Full text output produced by the Attacker agent.

    Returns:
        A prompt string for Ollama /api/generate.
    """
    system = (
        "You are a senior defensive security engineer and IoT hardening specialist. "
        "You have just reviewed a red-team attack chain against one of your devices. "
        "Your role is to produce a comprehensive, ACTIONABLE mitigation report in "
        "clean Markdown format that directly neutralises each step of the attack chain."
    )

    user = (
        f"Device Information:\n{device_context}\n\n"
        f"Red-Team Attack Chain:\n{attacker_output}\n\n"
        f"Generate a mitigation and hardening report using the EXACT structure below (Markdown format):\n\n"
        f"### Executive Summary\n"
        f"A 2-3 sentence overview of the recommended defensive posture.\n\n"
        f"### Mitigation Step 1 — [Name matching attacker phase]\n"
        f"- **Risk Addressed:** describe the specific threat being neutralised\n"
        f"- **Action Required:** the exact command, config change, or patch to apply\n"
        f"- **Verification:** how to confirm the fix is effective\n\n"
        f"(Repeat for each attacker phase)\n\n"
        f"### Network Segmentation Plan\n"
        f"- Describe VLAN or firewall rules to isolate this device type.\n"
        f"- Include specific subnet/port recommendations.\n\n"
        f"### Patch Priority Matrix\n"
        f"Use this format:\n"
        f"- CRITICAL: [item] — immediate action required\n"
        f"- HIGH: [item] — action within 24 hours\n"
        f"- MEDIUM: [item] — action within 1 week\n\n"
        f"Be specific. Provide exact commands, firewall rules, and firmware update paths."
    )

    return f"<|system|>\n{system}\n<|user|>\n{user}\n<|assistant|>\n"


# ═══════════════════════════════════════════════════════════════════════════════
#  Device Context Formatter
# ═══════════════════════════════════════════════════════════════════════════════

def _format_device_context(device: "Device") -> str:
    """
    Converts a Device ORM instance into a human-readable string suitable for
    injection into LLM prompts.

    The format is intentionally plain text rather than JSON so the model
    receives prose-like context that works well with instruction-tuned models.

    Args:
        device: A SQLAlchemy Device ORM instance.

    Returns:
        A formatted multi-line string.
    """
    # Build a readable port list
    port_lines: list[str] = []
    for p in device.ports:
        svc = p.get("service") or "unknown"
        banner = p.get("banner")
        banner_str = f" [{banner}]" if banner else ""
        port_lines.append(
            f"  - {p.get('port')}/{p.get('proto', 'tcp')}  ({svc}){banner_str}"
        )

    ports_str = "\n".join(port_lines) if port_lines else "  (none detected)"

    return (
        f"IP Address    : {device.ip_address}\n"
        f"MAC Address   : {device.mac_address or 'unknown'}\n"
        f"Hostname      : {device.hostname or 'unknown'}\n"
        f"OS Fingerprint: {device.os_fingerprint or 'unknown'}\n"
        f"Open Ports    :\n{ports_str}\n"
        f"First Seen    : {device.discovered_at}\n"
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Ollama API Client
# ═══════════════════════════════════════════════════════════════════════════════

async def _call_ollama_with_retry(
    model: str,
    prompt: str,
    *,
    max_retries: int = MAX_RETRIES,
) -> str:
    """
    Calls the local Ollama `/api/generate` endpoint with automatic retries.

    CRITICAL VRAM PARAMETER: `keep_alive=0`
    ----------------------------------------
    Every request sets `keep_alive: 0` in the JSON body.  Ollama interprets
    this as: "unload this model from GPU memory immediately when generation
    completes, rather than keeping it hot for future requests."

    On an RTX 3050 Ti with 4 GB VRAM this is mandatory.  Without it:
      1. Attacker model loads into VRAM (e.g. ~4 GB for 7b-q4).
      2. Attacker generation completes — model stays resident (default 5 min).
      3. Defender model tries to load → CUDA OOM → RuntimeError / crash.

    With `keep_alive=0`:
      1. Attacker model loads → generates → immediately unloads.
      2. VRAM is now free.
      3. Defender model loads → generates → immediately unloads.

    Args:
        model:       Ollama model tag (e.g. "qwen2.5:3b").
        prompt:      The full prompt string.
        max_retries: How many times to retry on transient failures.

    Returns:
        The raw text response from the model.

    Raises:
        RuntimeError: If all retries are exhausted or a non-transient error occurs.
    """
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,  # Wait for the full response before returning
        "keep_alive": 0,  # ← CRITICAL: unload immediately to free 4 GB VRAM
        "options": {
            "temperature": TEMPERATURE,
            "num_predict": MAX_TOKENS,   # Equivalent to max_tokens
            "num_ctx": 4096,             # Context window size
        },
    }

    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(
                "🤖  Ollama call — model=%s  attempt=%d/%d",
                model,
                attempt,
                max_retries,
            )

            async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
                response = await client.post(
                    f"{settings.OLLAMA_BASE_URL}/api/generate",
                    json=payload,
                )

            if response.status_code != 200:
                raise RuntimeError(
                    f"Ollama returned HTTP {response.status_code}: {response.text}"
                )

            data = response.json()

            # Ollama's /api/generate (non-streaming) puts the response in `response`
            text: str = data.get("response", "").strip()

            if not text:
                raise ValueError("Ollama returned an empty response body.")

            logger.info(
                "✅  Ollama response received — model=%s  tokens_generated≈%d",
                model,
                len(text.split()),
            )
            return text

        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            # Transient errors — Ollama may still be loading the model
            last_error = exc
            wait = BACKOFF_BASE ** attempt
            logger.warning(
                "⚠️  Ollama connection error (attempt %d/%d): %s — retrying in %.1f s",
                attempt,
                max_retries,
                exc,
                wait,
            )
            await asyncio.sleep(wait)

        except (RuntimeError, ValueError) as exc:
            # Non-transient (bad response, empty output) — fail immediately
            logger.error("❌  Ollama non-transient error: %s", exc)
            raise

    # All retries exhausted
    raise RuntimeError(
        f"Ollama call to model '{model}' failed after {max_retries} attempts. "
        f"Last error: {last_error}"
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Public Entry Point
# ═══════════════════════════════════════════════════════════════════════════════

async def run_dual_agent_analysis(device: "Device") -> tuple[str, str]:
    """
    Orchestrates the full two-brain LLM analysis pipeline.

    Execution is SEQUENTIAL (Attacker first, then Defender) — never concurrent.
    See module docstring for the VRAM safety rationale.

    Args:
        device: The SQLAlchemy Device ORM instance to analyse.

    Returns:
        A tuple of (attacker_chain: str, defender_mitigation: str).
        On failure of either agent, a descriptive error string is returned
        for that slot so the report is always persisted (fail-soft strategy).
    """
    device_context = _format_device_context(device)
    logger.info("🔴  Starting Attacker agent for device %s", device.ip_address)

    # ── Step 1: Attacker Agent ────────────────────────────────────────────────
    # Model: qwen2.5-coder — code-aware model, better at CVE / exploit reasoning
    attacker_chain: str
    try:
        attacker_prompt = _build_attacker_prompt(device_context)
        attacker_chain = await _call_ollama_with_retry(
            model=settings.LLM_ATTACKER_MODEL,
            prompt=attacker_prompt,
        )
        logger.info("🔴  Attacker agent complete for device %s", device.ip_address)
    except Exception as exc:
        logger.error("❌  Attacker agent failed: %s", exc)
        attacker_chain = (
            f"[Attacker analysis unavailable — Ollama error: {exc}]\n"
            f"Ensure Ollama is running and model '{settings.LLM_ATTACKER_MODEL}' "
            f"is pulled (`ollama pull {settings.LLM_ATTACKER_MODEL}`)."
        )

    # ── Step 2: Defender Agent ────────────────────────────────────────────────
    # The Attacker model has been unloaded (keep_alive=0).  VRAM is now free.
    # Model: qwen2.5:3b — smaller, faster; sufficient for mitigation prose
    logger.info("🔵  Starting Defender agent for device %s", device.ip_address)

    defender_mitigation: str
    try:
        defender_prompt = _build_defender_prompt(device_context, attacker_chain)
        defender_mitigation = await _call_ollama_with_retry(
            model=settings.LLM_DEFENDER_MODEL,
            prompt=defender_prompt,
        )
        logger.info("🔵  Defender agent complete for device %s", device.ip_address)
    except Exception as exc:
        logger.error("❌  Defender agent failed: %s", exc)
        defender_mitigation = (
            f"[Defender analysis unavailable — Ollama error: {exc}]\n"
            f"Ensure Ollama is running and model '{settings.LLM_DEFENDER_MODEL}' "
            f"is pulled (`ollama pull {settings.LLM_DEFENDER_MODEL}`)."
        )

    return attacker_chain, defender_mitigation
