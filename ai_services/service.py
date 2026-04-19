"""
AI Service — uses Groq's free API (OpenAI-compatible).
Groq is free at console.groq.com — no billing required.

Returns:
    {
        "reply":      str,    — the AI-generated response
        "confidence": float,  — 0.0–1.0 self-assessed answer quality
    }

Fallback: on any error, returns confidence=0.0 so the caller
escalates to a human agent automatically.
"""

import json
import logging
from typing import TypedDict

from django.conf import settings

logger = logging.getLogger(__name__)


class AIResponse(TypedDict):
    reply: str
    confidence: float


SYSTEM_PROMPT = """You are a helpful customer support assistant.
Answer the user's question clearly and concisely.

At the end of your response, on a new line, output ONLY the following JSON
(no markdown, no extra text):
{"confidence": <float between 0.0 and 1.0>}

Use a high confidence (>= 0.75) only when you are certain of the answer.
Use a low confidence (< 0.75) when the question is ambiguous, requires
account-specific information, or is outside your knowledge."""


async def get_ai_response(user_message: str) -> AIResponse:
    """
    Async — safe to call from a Django Channels consumer.
    Uses Groq's OpenAI-compatible API with the free llama model.
    """
    try:
        from openai import AsyncOpenAI

        # Groq is OpenAI-compatible — just swap the base_url and key
        client = AsyncOpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1",
        )

        response = await client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.3,
            max_tokens=512,
        )

        raw_content = response.choices[0].message.content.strip()
        return _parse_response(raw_content)

    except Exception as exc:
        logger.error("Groq API error: %s", exc)
        return _fallback_response()


def _parse_response(raw: str) -> AIResponse:
    """Split model output into reply text and the confidence JSON line."""
    lines = raw.strip().splitlines()

    confidence = 0.0
    reply_lines = lines

    for i in range(len(lines) - 1, -1, -1):
        candidate = lines[i].strip()
        if candidate.startswith("{") and "confidence" in candidate:
            try:
                parsed = json.loads(candidate)
                confidence = float(parsed.get("confidence", 0.0))
                confidence = max(0.0, min(1.0, confidence))
                reply_lines = lines[:i]
                break
            except (json.JSONDecodeError, ValueError):
                pass

    reply = "\n".join(reply_lines).strip()
    if not reply:
        reply = raw

    logger.debug("Groq reply (conf=%.2f): %s", confidence, reply[:80])
    return {"reply": reply, "confidence": confidence}


def _fallback_response() -> AIResponse:
    return {
        "reply": (
            "I'm sorry, I'm having trouble processing your request right now. "
            "A support agent will assist you shortly."
        ),
        "confidence": 0.0,
    }
