#!/usr/bin/env python3
"""
Compatibility Scoring Engine for LLM Navigator
Computes suitability scores based on hardware profile and model requirements.
Uses curated AMD-verified models + Hugging Face API for live recommendations.
"""

import json
import sys
from typing import Optional

# Curated AMD-verified models (tested on ROCm / llama.cpp)
# These appear first and get the "Verified on AMD" badge
CURATED_AMD_MODELS = [
    {
        "id": "mistral-7b-q4",
        "name": "Mistral-7B-Instruct-Q4",
        "size_gb": 4.1,
        "vram_min_gb": 6,
        "vram_recommended_gb": 8,
        "precision": "Q4",
        "context": 4096,
        "rocm_compatible": True,
        "task_types": ["chat", "instruct", "code"],
        "verified_on_amd": True,
    },
    {
        "id": "llama-3.2-3b-q4",
        "name": "Llama-3.2-3B-Instruct-Q4",
        "size_gb": 1.9,
        "vram_min_gb": 4,
        "vram_recommended_gb": 6,
        "precision": "Q4",
        "context": 4096,
        "rocm_compatible": True,
        "task_types": ["chat", "instruct"],
        "verified_on_amd": True,
    },
    {
        "id": "phi-2-q4",
        "name": "Phi-2-Q4",
        "size_gb": 1.6,
        "vram_min_gb": 3,
        "vram_recommended_gb": 4,
        "precision": "Q4",
        "context": 2048,
        "rocm_compatible": True,
        "task_types": ["chat", "code"],
        "verified_on_amd": True,
    },
    {
        "id": "mistral-7b-q8",
        "name": "Mistral-7B-Instruct-Q8",
        "size_gb": 7.5,
        "vram_min_gb": 10,
        "vram_recommended_gb": 12,
        "precision": "Q8",
        "context": 4096,
        "rocm_compatible": True,
        "task_types": ["chat", "instruct", "code"],
        "verified_on_amd": True,
    },
    {
        "id": "llama-3.1-8b-q4",
        "name": "Llama-3.1-8B-Instruct-Q4",
        "size_gb": 4.7,
        "vram_min_gb": 6,
        "vram_recommended_gb": 8,
        "precision": "Q4",
        "context": 8192,
        "rocm_compatible": True,
        "task_types": ["chat", "instruct", "code"],
        "verified_on_amd": True,
    },
    {
        "id": "qwen2-7b-q4",
        "name": "Qwen2-7B-Instruct-Q4",
        "size_gb": 4.1,
        "vram_min_gb": 6,
        "vram_recommended_gb": 8,
        "precision": "Q4",
        "context": 4096,
        "rocm_compatible": True,
        "task_types": ["chat", "instruct", "code"],
        "verified_on_amd": True,
    },
]


def compute_suitability_score(
    model: dict,
    vram_gb: float,
    ram_gb: float,
    rocm_available: bool,
    cpu_only: bool = False,
) -> dict:
    """
    Compute suitability score for a model given hardware profile.
    Returns score 0-100 and recommendation metadata.
    """
    score = 100
    reasons = []
    feasibility = "yes"

    vram_min = model.get("vram_min_gb", 99)
    vram_rec = model.get("vram_recommended_gb", vram_min + 2)

    # VRAM check
    if cpu_only or vram_gb == 0:
        # CPU-only: prefer smallest models
        if model["size_gb"] > 2:
            score -= 40
            reasons.append("Large model for CPU-only; prefer <3B")
        if model["vram_min_gb"] > 4:
            score -= 30
            reasons.append("Model too large for CPU fallback")
    else:
        if vram_gb < vram_min:
            score -= 50
            feasibility = "no"
            reasons.append(f"VRAM {vram_gb}GB < required {vram_min}GB")
        elif vram_gb < vram_rec:
            score -= 15
            reasons.append(f"VRAM below recommended {vram_rec}GB; may throttle")
        else:
            reasons.append("VRAM sufficient")

    # ROCm compatibility
    if model.get("rocm_compatible") and not rocm_available and not cpu_only:
        score -= 20
        reasons.append("ROCm not detected; GPU acceleration may be limited")

    # RAM check (for CPU offload / system memory)
    if ram_gb < 8 and model["size_gb"] > 4:
        score -= 25
        reasons.append("Low system RAM for large model")

    score = max(0, min(100, score))

    return {
        "score": score,
        "feasibility": feasibility,
        "reasons": reasons,
        "estimated_vram_gb": model.get("vram_recommended_gb", vram_min),
        "recommended_precision": model.get("precision", "Q4"),
    }


def _get_model_list() -> list:
    """Build model list: HF models when API succeeds, else fallback to curated only."""
    try:
        from hf_models import fetch_hf_models
        hf_models = fetch_hf_models(limit=25)
        if hf_models:
            return hf_models
    except Exception:
        pass
    return list(CURATED_AMD_MODELS)


def get_recommendations(hardware_profile: dict, top_n: int = 5) -> list:
    """
    Get top N model recommendations based on hardware profile.
    Uses curated AMD-verified models + Hugging Face API (when available).
    """
    gpu = hardware_profile.get("gpu", {})
    rocm = hardware_profile.get("rocm", {})
    system = hardware_profile.get("system", {})

    vram_gb = gpu.get("vram_gb", 0) or 0
    ram_gb = system.get("ram_gb", 0) or 0
    rocm_available = rocm.get("available", False) or gpu.get("rocm_visible", False)
    cpu_only = vram_gb == 0 and not rocm_available

    model_list = _get_model_list()
    results = []
    for model in model_list:
        suit = compute_suitability_score(
            model, vram_gb, ram_gb, rocm_available, cpu_only
        )
        results.append({
            **model,
            "suitability": suit,
        })

    # Sort by score descending, then verified-on-AMD first, then smaller size
    results.sort(key=lambda x: (
        -x["suitability"]["score"],
        not x.get("verified_on_amd", False),
        x["size_gb"],
    ))

    return results[:top_n]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: compatibility_engine.py <hardware_json>"}))
        sys.exit(1)

    try:
        hw = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        hw = json.loads(sys.argv[1].replace("'", '"'))

    recs = get_recommendations(hw, top_n=6)
    print(json.dumps(recs, indent=2))
