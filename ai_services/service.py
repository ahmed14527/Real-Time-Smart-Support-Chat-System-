"""
AI Service — wraps the OpenAI Chat Completions API.

Returns:
    {
        "reply":      str,    — the AI-generated response
        "confidence": float,  — 0.0–1.0 estimate of answer quality
    }

Confidence is derived from the model's own self-assessment via a structured
prompt instruction.  This avoids relying on log-probs (not exposed in the
standard completions API) and keeps the integration simple.

Fallback: if OpenAI is unreachable or returns an error, we return a safe
canned reply with confidence=0.0 so the caller escalates to a human agent.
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

    Args:
        user_message: Raw text sent by the customer.

    Returns:
        AIResponse with reply and confidence.
    """
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.3,   # lower temperature → more deterministic, fewer hallucinations
            max_tokens=512,
        )

        raw_content = response.choices[0].message.content.strip()
        return _parse_response(raw_content)

    except Exception as exc:
        logger.error("OpenAI API error: %s", exc)
        return _fallback_response()


def _parse_response(raw: str) -> AIResponse:
    """Split the model output into the reply text and the confidence JSON."""
    # The model is instructed to put the JSON on the last line
    lines = raw.strip().splitlines()

    confidence = 0.0
    reply_lines = lines

    # Walk backwards to find the confidence JSON block
    for i in range(len(lines) - 1, -1, -1):
        candidate = lines[i].strip()
        if candidate.startswith("{") and "confidence" in candidate:
            try:
                parsed = json.loads(candidate)
                confidence = float(parsed.get("confidence", 0.0))
                # Clamp to [0, 1]
                confidence = max(0.0, min(1.0, confidence))
                reply_lines = lines[:i]
                break
            except (json.JSONDecodeError, ValueError):
                pass  # leave confidence at 0.0 and use full text as reply

    reply = "\n".join(reply_lines).strip()
    if not reply:
        reply = raw  # safety: return the full raw response if parsing fails

    logger.debug("AI reply (conf=%.2f): %s", confidence, reply[:80])
    return {"reply": reply, "confidence": confidence}


def _fallback_response() -> AIResponse:
    return {
        "reply": (
            "I'm sorry, I'm having trouble processing your request right now. "
            "A support agent will assist you shortly."
        ),
        "confidence": 0.0,
    }
