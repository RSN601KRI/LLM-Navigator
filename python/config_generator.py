#!/usr/bin/env python3
"""
Config Generator for LLM Navigator
Produces runtime config, launch command, and environment variables.
"""

import json
import sys
import os
from typing import Optional


def generate_config(
    model_id: str,
    model_name: str,
    precision: str,
    estimated_vram_gb: float,
    context: int = 4096,
    ngl: Optional[int] = None,
    platform: str = "win32",
    hf_id: Optional[str] = None,
) -> dict:
    """
    Generate launch configuration for a model.
    ngl = number of layers to offload to GPU (None = auto from VRAM).
    """
    # Default ngl based on estimated VRAM
    if ngl is None:
        if estimated_vram_gb >= 12:
            ngl = 41  # Full offload for 7B+
        elif estimated_vram_gb >= 8:
            ngl = 35
        elif estimated_vram_gb >= 6:
            ngl = 33
        elif estimated_vram_gb >= 4:
            ngl = 20
        else:
            ngl = 0  # CPU only

    ext = "bat" if platform == "win32" else "sh"
    script_name = f"run_{model_id}.{ext}"

    # Environment variables for ROCm
    env_vars = {
        "HIP_VISIBLE_DEVICES": "0",
        "HSA_OVERRIDE_GFX_VERSION": "10.3.0",  # Adjust per GPU if needed
    }

    # llama.cpp style launch (common for GGUF)
    model_file = f"{model_id}.gguf"
    launch_args = [
        "-m", model_file,
        "-ngl", str(ngl),
        "-c", str(context),
    ]

    launch_cmd = " ".join(f'"{a}"' if " " in str(a) else str(a) for a in launch_args)

    out = {
        "model": model_name,
        "model_id": model_id,
        "runtime": "llama.cpp ROCm" if platform != "win32" else "llama.cpp (ROCm/CPU)",
        "precision": precision,
        "estimated_vram_gb": f"{estimated_vram_gb:.1f} GB",
        "context_length": context,
        "ngl_layers": ngl,
        "launch_command": f"./main {launch_cmd}" if platform != "win32" else f"main.exe {launch_cmd}",
        "script_name": script_name,
        "environment_variables": env_vars,
        "model_file": model_file,
        "expected_memory_usage": f"~{estimated_vram_gb:.1f} GB VRAM",
    }
    if hf_id:
        out["hf_download_url"] = f"https://huggingface.co/{hf_id}"
    return out


def generate_shell_script(config: dict, platform: str = "win32") -> str:
    """Generate executable shell/batch script content."""
    env = config.get("environment_variables", {})
    cmd = config.get("launch_command", "")

    if platform == "win32":
        lines = ["@echo off", "echo LLM Navigator - Launching model", ""]
        for k, v in env.items():
            lines.append(f"set {k}={v}")
        lines.append("")
        lines.append(cmd)
        lines.append("pause")
        return "\r\n".join(lines)
    else:
        lines = ["#!/bin/bash", 'echo "LLM Navigator - Launching model"', ""]
        for k, v in env.items():
            lines.append(f"export {k}={v}")
        lines.append("")
        lines.append(cmd)
        return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: config_generator.py <model_recommendation_json>"}))
        sys.exit(1)

    try:
        rec = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        rec = json.loads(sys.argv[1].replace("'", '"'))

    model_id = rec.get("id", "unknown")
    model_name = rec.get("name", "Unknown Model")
    precision = rec.get("precision", "Q4")
    suit = rec.get("suitability", {})
    estimated = suit.get("estimated_vram_gb", rec.get("vram_recommended_gb", 6))
    context = rec.get("context", 4096)

    platform = "win32" if sys.platform == "win32" else "linux"
    config = generate_config(
        model_id=model_id,
        model_name=model_name,
        precision=precision,
        estimated_vram_gb=float(estimated),
        context=context,
        platform=platform,
    )

    config["shell_script_content"] = generate_shell_script(config, platform)
    print(json.dumps(config, indent=2))
