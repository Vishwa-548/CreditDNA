"""
Thin wrapper around Google's Gemini API (the REST-based `google-genai` SDK —
deliberately not the older gRPC-based `google-generativeai`, to avoid the
class of Windows gRPC/DNS hangs already hit with Firestore) for document
OCR/NLP extraction and authenticity-risk analysis.

Every call is defensive: on any failure (missing/invalid key, quota, network,
a response that isn't valid JSON) it returns an explicit "unavailable"
result instead of raising or inventing data. Callers must surface that as
"extraction unavailable / requires manual review" — never proceed as if the
model succeeded.
"""
import json
import re
from typing import Any, Dict, List, Optional

from app.config import settings

_client = None
_client_init_attempted = False


def _get_client():
    global _client, _client_init_attempted
    if _client_init_attempted:
        return _client
    _client_init_attempted = True
    if not settings.GEMINI_API_KEY:
        return None
    try:
        from google import genai
        from google.genai import types
        # Bounded timeout so a network/quota issue fails the request within a
        # reasonable window instead of hanging it indefinitely (ms).
        _client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=45_000),
        )
    except Exception as exc:
        print(f"[gemini_client] Could not initialize client: {exc}")
        _client = None
    return _client


def _extract_json(text: str) -> Optional[Any]:
    """Gemini sometimes wraps JSON in ```json fences or adds prose around it."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\}|\[.*\])\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if brace_match:
            text = brace_match.group(1)
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def generate_json(
    prompt: str,
    *,
    file_bytes: Optional[bytes] = None,
    mime_type: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Call Gemini with a text prompt (optionally + an inline file for multimodal
    input, e.g. a scanned document) and parse the response as JSON.

    Returns {"available": True, "data": {...}} on success, or
    {"available": False, "error": "..."} on any failure. Never raises.
    """
    client = _get_client()
    if client is None:
        return {"available": False, "error": "Gemini API key not configured or client failed to initialize"}

    try:
        from google.genai import types
        contents: List[Any] = [prompt]
        if file_bytes is not None and mime_type:
            contents.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        text = response.text or ""
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}

    parsed = _extract_json(text)
    if parsed is None:
        return {"available": False, "error": "Model response was not valid JSON", "raw": text[:500]}

    return {"available": True, "data": parsed}


def is_configured() -> bool:
    return _get_client() is not None
