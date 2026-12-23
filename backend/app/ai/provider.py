"""Bounded server-side chat requests. Never return provider error bodies."""
import asyncio
import json
import time

import httpx

from backend.app.core import config
from backend.app.services.confidentiality import has_secret

_lock = asyncio.Lock()
_retry_at = 0.0


async def groq_json(prompt: str, fields: tuple[str, ...], tokens: int = 768) -> tuple[bool, str]:
    global _retry_at
    if config.AI_PROVIDER != "groq" or not config.GROQ_API_KEY or config.AI_ERROR:
        return False, config.AI_ERROR or "Groq is not configured."
    if _lock.locked():
        return False, "AI is busy. Retry shortly."
    if time.monotonic() < _retry_at:
        return False, "HTTP 429"
    schema = {
        "type": "object", "additionalProperties": False, "required": list(fields),
        "properties": {field: {"type": "string"} for field in fields},
    }
    payload = {
        "model": config.GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "Provide Docker guidance in JSON. Never claim you inspected files or found vulnerabilities. Never provide secrets."},
            {"role": "user", "content": prompt},
        ],
        "max_completion_tokens": tokens,
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "docker_result", "strict": True, "schema": schema}},
    }
    if config.GROQ_MODEL.startswith("openai/gpt-oss-"):
        payload["reasoning_effort"] = "low"
    try:
        async with _lock, asyncio.timeout(30), httpx.AsyncClient(timeout=25, trust_env=False) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"}, json=payload,
            )
            if response.status_code == 429:
                delay = response.headers.get("retry-after", "")
                _retry_at = time.monotonic() + (int(delay) if delay.isascii() and delay.isdigit() and len(delay) <= 6 else 60)
            if response.status_code != 200:
                return False, f"HTTP {response.status_code}"
            choice = response.json()["choices"][0]
            if choice["finish_reason"] != "stop":
                return False, "Groq returned an incomplete response. Retry later."
            content = choice["message"]["content"]
            if not isinstance(content, str) or len(content) > 16384 or config.GROQ_API_KEY in content:
                raise ValueError
            result = json.loads(content)
            if (not isinstance(result, dict) or set(result) != set(fields)
                    or any(not isinstance(v, str) or not v.strip() or has_secret(v)
                           or config.GROQ_API_KEY in v for v in result.values())):
                raise ValueError
            return True, content
    except (TimeoutError, httpx.TimeoutException):
        return False, "Groq timed out. Retry later."
    except httpx.HTTPError:
        return False, "Groq is unreachable. Retry later."
    except (ValueError, TypeError, KeyError, IndexError, RecursionError, UnicodeError):
        return False, "Invalid Groq response. Static analysis is available."


async def query_advice(prompt: str) -> tuple[bool, str]:
    if config.AI_ERROR:
        return False, config.AI_ERROR
    return await groq_json(prompt, ("advice",))
