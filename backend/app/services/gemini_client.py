import os
import json
from typing import List


def get_gemini_models() -> List[str]:
    """Return prioritized Gemini model list, avoiding retired/slow models."""
    primary = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    return list(dict.fromkeys([
        primary,
        "gemini-2.5-flash",
        "gemini-3-flash-preview",
        "gemini-flash-latest",
    ]))


def create_gemini_client(api_key: str, timeout_ms: int = 30000):
    """Create a Google GenAI client with bounded timeout and fast retry options."""
    from google import genai
    from google.genai import types

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(
                attempts=2,
                initial_delay=0.5,
                max_delay=2.0,
            ),
        ),
    )


def parse_json_response(raw_text: str) -> dict:
    """Parse JSON returned by an LLM, stripping markdown code fences if present."""
    text = (raw_text or "").strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return json.loads(text.strip())
