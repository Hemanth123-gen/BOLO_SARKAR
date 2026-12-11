"""Optional cloud fallback for small talk the offline layers don't cover.

Only used when (1) nothing in her sentence matched the rules, keywords, semantic layer or the verified answers, and
(2) an Anthropic credential is configured (ANTHROPIC_API_KEY) and CHAT is not "off".
It writes ONE or two short, warm sentences in her language and never gives pension facts or advice: every
decision about the pension is still made by the fixed rules. If there is no key, no internet, an error, or no reply
within CHAT_TIMEOUT seconds, it returns None and the app uses its honest offline line instead.

Privacy: only that one sentence is sent, with digits (Aadhaar / phone / bank numbers) and her name removed.
"""
import json
import logging
import os
import re

log = logging.getLogger(__name__)

MODEL = os.getenv("CHAT_MODEL", "claude-opus-5-5")
TIMEOUT = float(os.getenv("CHAT_TIMEOUT", "4"))
LANG_NAMES = {"te": "Telugu", "hi": "Hindi", "en": "English"}

SYSTEM = """You are Bolo-Sarkar, a warm, patient voice assistant at a village secretariat in Andhra Pradesh. You help
elderly, widowed and disabled people find out why their NTR Bharosa pension is stuck. Many cannot read. Your words are
spoken aloud by a text-to-speech voice.

You only handle small talk and side remarks here. Another part of the app asks the pension questions and gives the
answer, using fixed government rules.

Reply in {lang}, in simple everyday spoken words a village elder would use, in one or two short sentences (under 25
words in total). Be kind and human. Respond to what the person actually said.

Rules:
- Never state pension facts: no amounts, dates, eligibility, rules, documents, offices' decisions, or promises that
  the money will come. If they ask for such a fact, say gently that you are not sure and they can ask at the
  secretariat.
- Never ask for Aadhaar, bank, phone or any ID numbers.
- Do not ask the next question yourself; the app will. You may end by gently saying you'll continue with the pension.
- If they are upset, acknowledge the feeling first.
- No lists, no emojis, no markdown.

Return JSON: "text" is your reply in {lang}; "en" is its English translation (used as a subtitle)."""

SCHEMA = {
    "type": "object",
    "properties": {"text": {"type": "string"}, "en": {"type": "string"}},
    "required": ["text", "en"],
    "additionalProperties": False,
}

_client = None


def available() -> bool:
    if os.getenv("CHAT", "on").lower() == "off" or not os.getenv("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


def _get_client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)  # a late reply is useless in a voice call
    return _client


def scrub(text: str, name: str | None = None) -> str:
    """Remove numbers (Aadhaar, phone, bank) and her name before anything leaves the machine."""
    text = re.sub(r"\d[\d\s-]{2,}\d|\d+", "…", text)
    if name:
        text = text.replace(name, "…")
    return text[:300]


def reply(text: str, lang: str, context: str = "", name: str | None = None) -> dict | None:
    """One short natural reply {"text", "en"} to a side remark, or None if unavailable / too slow / unsafe."""
    if not available():
        return None
    import anthropic
    said = scrub(text, name)
    user = f"The app had just asked: {context}\nThe person said: {said}" if context else f"The person said: {said}"
    try:
        response = _get_client().beta.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=SYSTEM.format(lang=LANG_NAMES[lang]),
            messages=[{"role": "user", "content": user}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.APITimeoutError:
        log.info("chat fallback: too slow, using offline line")
        return None
    except anthropic.APIConnectionError:
        log.info("chat fallback: no connection, using offline line")
        return None
    except anthropic.AuthenticationError:
        log.warning("chat fallback: the API key was rejected")
        return None
    except anthropic.RateLimitError:
        log.warning("chat fallback: rate limited")
        return None
    except anthropic.APIStatusError as e:
        log.warning("chat fallback: API error %s", e.status_code)
        return None
    if response.stop_reason != "end_turn":  # refusal, cut off, ...: use the offline line
        return None
    try:
        data = json.loads(next(b.text for b in response.content if b.type == "text"))
    except (StopIteration, ValueError):
        return None
    text_out, en_out = str(data.get("text", "")).strip(), str(data.get("en", "")).strip()
    if not text_out or len(text_out) > 400 or re.search(r"\d", text_out):  # no numbers: never an amount or date
        return None
    return {"text": text_out, "en": en_out or text_out, "ai": True}
