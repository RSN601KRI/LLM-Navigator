#!/usr/bin/env python3
"""
Hugging Face model fetcher for LLM Navigator.
Fetches GGUF models from the Hub and normalizes metadata for compatibility scoring.
"""

import os
import re
from typing import Optional

# Load .env so HF_TOKEN is available (same pattern as exa_client)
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

# Size estimates: param_count -> (Q4 size_gb, Q8 size_gb)
_SIZE_ESTIMATES = {
    1: (0.6, 1.2),
    2: (1.2, 2.4),
    3: (1.9, 3.8),
    4: (2.5, 5.0),
    5: (3.0, 6.0),
    7: (4.1, 8.2),
    8: (4.7, 9.4),
    10: (5.8, 11.6),
    12: (7.0, 14.0),
    13: (7.6, 15.2),
    70: (39, 78),
}


def _parse_model_id(model_id: str) -> tuple[Optional[int], Optional[str]]:
    """Extract param size (e.g. 7) and precision (e.g. Q4) from model id."""
    params = None
    precision = "Q4"
    # Match 7b, 7B, 70b, 13b, etc.
    m = re.search(r"(\d+)\s*[bB]", model_id, re.IGNORECASE)
    if m:
        p = int(m.group(1))
        if p >= 70:
            params = 70
        elif p >= 13:
            params = 13
        elif p >= 12:
            params = 12
        elif p >= 10:
            params = 10
        elif p >= 8:
            params = 8
        elif p >= 7:
            params = 7
        elif p >= 5:
            params = 5
        elif p >= 4:
            params = 4
        elif p >= 3:
            params = 3
        elif p >= 2:
            params = 2
        elif p >= 1:
            params = 1
    # Match Q4, Q8, q4_k_m, Q5_K_M, etc.
    qm = re.search(r"[Qq](\d)[_Kk]?", model_id)
    if qm:
        q = int(qm.group(1))
        precision = f"Q{q}" if q <= 8 else "Q8"
    return params, precision


def _estimate_vram(size_gb: float, precision: str) -> tuple[float, float]:
    """Return (vram_min_gb, vram_recommended_gb)."""
    factor = 1.25 if "Q4" in precision or "Q5" in precision else 1.35
    vram_min = max(4, round(size_gb * factor, 1))
    vram_rec = vram_min + 2
    return vram_min, vram_rec


def fetch_hf_models(limit: int = 25) -> list[dict]:
    """
    Fetch GGUF models from Hugging Face Hub.
    Returns list of model dicts compatible with compatibility_engine.
    On failure, returns empty list.
    """
    try:
        from huggingface_hub import HfApi
    except ImportError:
        return []

    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if not token or token in ("your-hf-token-here", ""):
        token = None

    api = HfApi(token=token)
    models_out = []
    seen_normalized = set()

    try:
        # Top GGUF models by downloads (filter=gguf matches library:gguf on Hub)
        models = list(api.list_models(
            filter="gguf",
            sort="downloads",
            limit=limit * 2,  # fetch extra, filter some out
        ))
    except Exception as e:
        import sys
        print(f"[HF] fetch failed: {e}", file=sys.stderr)
        return []

    for m in models:
        if len(models_out) >= limit:
            break
        model_id = m.id
        params, precision = _parse_model_id(model_id)
        if not params or params not in _SIZE_ESTIMATES:
            continue
        q4_size, q8_size = _SIZE_ESTIMATES[params]
        size_gb = q4_size if "Q4" in precision or "Q5" in precision else min(q8_size, q4_size * 2)
        vram_min, vram_rec = _estimate_vram(size_gb, precision)
        # Normalize name for dedup
        norm = f"{params}b-{precision}".lower()
        if norm in seen_normalized:
            continue
        seen_normalized.add(norm)

        # HF model id as repo path for download
        hf_id = model_id
        display_name = model_id.split("/")[-1] if "/" in model_id else model_id
        if len(display_name) > 50:
            display_name = display_name[:47] + "..."

        models_out.append({
            "id": hf_id.replace("/", "--").lower()[:60],
            "hf_id": hf_id,
            "name": display_name,
            "size_gb": round(size_gb, 1),
            "vram_min_gb": vram_min,
            "vram_recommended_gb": vram_rec,
            "precision": precision,
            "context": 4096,
            "rocm_compatible": True,  # GGUF runs with llama.cpp ROCm
            "task_types": ["chat", "instruct", "code"],
            "verified_on_amd": False,
            "source": "huggingface",
        })

    return models_out
