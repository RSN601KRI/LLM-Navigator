#!/usr/bin/env python3
"""
Groq API Client for LLM Navigator
Uses Groq for fast LLM responses after Exa search.
Loads GROQ_API_KEY from .env (via EXA_ENV_PATH or project root).
"""

import os
import json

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

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")


def chat(prompt: str, context: str = "", model: str = "llama-3.1-8b-instant") -> dict:
    """
    Call Groq Chat Completions API.
    Returns { "answer": str, "error": str | None }.
    """
    if not GROQ_API_KEY or GROQ_API_KEY == "your-groq-api-key-here":
        return {"answer": "", "error": "GROQ_API_KEY not configured"}

    system_content = (
        "You are a helpful assistant for LLM Navigator, focused on AMD GPUs, "
        "ROCm, and running LLMs locally. Use the provided context to answer. "
        "Be concise and practical."
    )
    if context:
        system_content += f"\n\nContext from search:\n{context[:4000]}"

    try:
        import urllib.request
        body = json.dumps({
            "model": model,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 1024,
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROQ_API_KEY}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
            text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return {"answer": text.strip(), "error": None}
    except Exception as e:
        return {"answer": "", "error": str(e)}


def is_configured() -> bool:
    return bool(GROQ_API_KEY and GROQ_API_KEY != "your-groq-api-key-here")
