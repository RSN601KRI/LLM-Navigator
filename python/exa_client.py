#!/usr/bin/env python3
"""
Exa API Client for LLM Navigator
Uses Exa for: AMD-compatible models, quantized variants, ROCm guides.
Loads EXA_API_KEY from .env (project root).
"""

import json
import os

# Load .env from EXA_ENV_PATH, or project root (parent of python/)
try:
    from dotenv import load_dotenv
    env_path = os.environ.get("EXA_ENV_PATH")
    if env_path:
        load_dotenv(env_path)
    else:
        _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        load_dotenv(os.path.join(_root, ".env"))
except ImportError:
    pass

EXA_API_KEY = os.environ.get("EXA_API_KEY")
EXA_BASE = "https://api.exa.ai"


def _request(query: str, num_results: int = 10, search_type: str = "auto"):
    """Call Exa search API. Returns (results, error_msg)."""
    if not EXA_API_KEY or EXA_API_KEY == "your-exa-api-key-here":
        return [], "EXA_API_KEY not set"

    try:
        import urllib.request
        import urllib.error
        body = json.dumps({
            "query": query,
            "numResults": num_results,
            "type": search_type,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{EXA_BASE}/search",
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-api-key": EXA_API_KEY,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode())
            results = data.get("results") or data.get("Results") or []
            return results, None
    except urllib.error.HTTPError as e:
        err_body = e.read().decode() if e.fp else str(e)
        return [], f"API error {e.code}: {err_body[:200]}"
    except urllib.error.URLError as e:
        reason = str(e.reason) if e.reason else str(e)
        if "11001" in reason or "getaddrinfo" in reason.lower():
            return [], "Cannot reach api.exa.ai. Check: (1) Internet connection, (2) Firewall/antivirus allowing Python, (3) DNS working (try ping api.exa.ai in CMD)."
        return [], f"Network error: {reason[:120]}"
    except Exception as e:
        return [], str(e)[:150]


def search_models(query: str, limit: int = 10):
    """
    Search for model-related content via Exa.
    Returns (results_list, error_msg).
    """
    results, err = _request(query, num_results=limit)
    if err:
        return [], err
    out = []
    for r in results:
        text = r.get("text") or r.get("snippet") or r.get("summary") or ""
        if isinstance(text, list):
            text = " ".join(str(t) for t in text)
        out.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "text": str(text)[:500],
        })
    return out, None


def search_rocm_guides():
    """Search for ROCm compatibility guides. Returns (results, error)."""
    return search_models("AMD ROCm LLM llama.cpp installation guide", limit=5)


def is_configured() -> bool:
    """True if EXA_API_KEY is set and valid."""
    return bool(EXA_API_KEY and EXA_API_KEY != "your-exa-api-key-here")
