#!/usr/bin/env python3
"""
LLM Navigator - Python Core Engine
Single entry point for Electron: hardware detection, compatibility, config generation.
"""

import json
import sys
import os

# Add script directory to path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from hardware_detector import detect_all
from compatibility_engine import get_recommendations
from config_generator import generate_config, generate_shell_script

try:
    from exa_client import search_models, search_rocm_guides, is_configured as exa_configured
except ImportError:
    search_models = search_rocm_guides = lambda *a, **k: []
    exa_configured = lambda: False

try:
    from groq_client import chat as groq_chat
except ImportError:
    groq_chat = None


def run(action: str, *args) -> str:
    """Dispatch to appropriate handler. Returns JSON string."""
    if action == "detect":
        data = detect_all()
        return json.dumps(data)

    if action == "recommend":
        if not args:
            return json.dumps({"error": "Missing hardware JSON"})
        try:
            hw = json.loads(args[0])
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid hardware JSON"})
        recs = get_recommendations(hw, top_n=8)
        return json.dumps(recs)

    if action == "config":
        if not args:
            return json.dumps({"error": "Missing model recommendation JSON"})
        try:
            rec = json.loads(args[0])
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid model JSON"})
        model_id = rec.get("id", "unknown")
        model_name = rec.get("name", "Unknown")
        precision = rec.get("precision", "Q4")
        suit = rec.get("suitability", {})
        estimated = suit.get("estimated_vram_gb", rec.get("vram_recommended_gb", 6))
        context = rec.get("context", 4096)
        hf_id = rec.get("hf_id")
        platform = "win32" if sys.platform == "win32" else "linux"
        config = generate_config(
            model_id=model_id,
            model_name=model_name,
            precision=precision,
            estimated_vram_gb=float(estimated),
            context=context,
            platform=platform,
            hf_id=hf_id,
        )
        config["shell_script_content"] = generate_shell_script(config, platform)
        return json.dumps(config)

    if action == "exa:status":
        return json.dumps({"configured": exa_configured()})

    if action == "exa:search":
        query = args[0] if args else "AMD ROCm compatible LLM models"
        results, err = search_models(query, limit=8)
        return json.dumps({"results": results, "query": query, "error": err})

    if action == "exa:rocm_guides":
        results, err = search_rocm_guides()
        return json.dumps({"results": results, "error": err})

    if action == "chat":
        if not args:
            return json.dumps({"answer": "", "sources": [], "error": "Missing query"})
        try:
            payload = json.loads(args[0]) if args[0].strip().startswith("{") else {"query": args[0]}
        except json.JSONDecodeError:
            payload = {"query": args[0]}
        query = payload.get("query", "")
        exa_query = payload.get("exa_query", query)
        if not groq_chat:
            return json.dumps({"answer": "", "sources": [], "error": "Groq client not available"})
        results, _ = search_models(exa_query, limit=6)
        context = "\n\n".join(
            f"- {r.get('title', '')}: {r.get('text', '')[:300]}"
            for r in results
        )
        out = groq_chat(query, context)
        if out.get("error"):
            return json.dumps({"answer": "", "sources": results, "error": out["error"]})
        return json.dumps({"answer": out["answer"], "sources": results, "error": None})

    return json.dumps({"error": f"Unknown action: {action}"})


if __name__ == "__main__":
    # CLI: engine.py <action> [json_arg]
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: engine.py detect|recommend|config|exa:status|exa:search|exa:rocm_guides [json]"}))
        sys.exit(1)

    action = sys.argv[1].lower()
    arg = sys.argv[2] if len(sys.argv) > 2 else ""

    try:
        result = run(action, arg)
        print(result)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
