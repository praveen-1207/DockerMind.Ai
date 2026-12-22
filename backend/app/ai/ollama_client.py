"""
DockMind AI - Local Ollama Client
Zero-Cost local LLM client using Ollama's HTTP API (CPU-optimized, sequential execution).
"""

import asyncio

from typing import Any
import httpx
from backend.app.core.config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_REQUEST_TIMEOUT


_inference = asyncio.Lock()


async def check_ollama_status() -> dict[str, Any]:
    """
    Checks if local Ollama daemon is reachable and whether the target model is installed.
    """
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=3.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                has_target = OLLAMA_MODEL in models
                return {
                    "running": True,
                    "target_model_installed": has_target,
                    "target_model": OLLAMA_MODEL,
                    "installed_models": models,
                    "error": None,
                }
    except Exception as e:
        return {
            "running": False,
            "target_model_installed": False,
            "target_model": OLLAMA_MODEL,
            "installed_models": [],
            "error": f"Cannot connect to Ollama at {OLLAMA_BASE_URL}. Run 'ollama serve' and 'ollama pull {OLLAMA_MODEL}'.",
        }

    return {
        "running": False,
        "target_model_installed": False,
        "target_model": OLLAMA_MODEL,
        "installed_models": [],
        "error": f"Ollama returned unexpected response.",
    }


async def query_ollama(prompt: str, system_prompt: str = "") -> tuple[bool, str]:
    """
    Sends prompt to local Ollama instance with CPU-optimized parameter limits.
    Returns (success, response_text).
    """
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt[:8000],
        "format": "json",
        "system": system_prompt or "You are DockMind AI, an expert Docker and DevOps engineer. Provide clean, secure, production-grade Docker configurations and concise build error diagnostics.",
        "stream": False,
        "options": {
            "num_predict": 512,
            "temperature": 0.2,
            "top_p": 0.9,
            "num_ctx": 4096,  # Hardware-conscious limit for 8GB RAM CPU
            "num_thread": 4,   # Fits Intel i5 CPU cores
        },
    }

    try:
        async with asyncio.timeout(OLLAMA_REQUEST_TIMEOUT), _inference, httpx.AsyncClient(trust_env=False, timeout=OLLAMA_REQUEST_TIMEOUT) as client:
            resp = await client.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload)
            if resp.status_code == 200:
                result = resp.json()
                answer = result.get("response") if isinstance(result, dict) else None
                if not isinstance(answer, str) or not answer.strip() or len(answer) > 8192:
                    return False, "Invalid Ollama response."
                return True, answer.strip()
            else:
                return False, f"Ollama API returned HTTP {resp.status_code}"
    except httpx.ConnectError:
        return False, f"Ollama daemon is not running on {OLLAMA_BASE_URL}. Start it with 'ollama serve'."
    except (TimeoutError, httpx.TimeoutException):
        return False, f"Ollama inference timed out after {OLLAMA_REQUEST_TIMEOUT}s on local CPU."
    except Exception as e:
        return False, "Ollama unavailable or response invalid."
