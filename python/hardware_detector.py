#!/usr/bin/env python3
"""
Hardware Detection Module for LLM Navigator
Detects GPU, ROCm, CPU, and RAM for AMD compatibility assessment.
"""

import subprocess
import sys
import json
import platform

try:
    import psutil
except ImportError:
    psutil = None


def run_cmd(cmd: str, shell: bool = True) -> str:
    """Run shell command and return output or 'Not Available' on failure."""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return result.stdout.strip() if result.returncode == 0 else "Not Available"
    except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
        return "Not Available"


def get_gpu_info() -> dict:
    """Detect AMD GPU and VRAM via ROCm tools."""
    gpu_data = {
        "vendor": "Unknown",
        "model": "Unknown",
        "vram_gb": 0,
        "compute_units": 0,
        "rocm_visible": False,
        "raw_rocm_smi": "",
        "raw_productname": "",
    }

    # Try rocm-smi first (AMD ROCm)
    rocm_smi = run_cmd("rocm-smi --showproductname --showmeminfo vram 2>nul" if sys.platform == "win32" else "rocm-smi --showproductname --showmeminfo vram 2>/dev/null")
    if rocm_smi and rocm_smi != "Not Available":
        gpu_data["raw_rocm_smi"] = rocm_smi
        gpu_data["rocm_visible"] = True

        # Parse VRAM (look for "VRAM Total Memory" or similar)
        for line in rocm_smi.split("\n"):
            line_lower = line.lower()
            if "vram" in line_lower and "total" in line_lower:
                try:
                    parts = line.split()
                    for i, p in enumerate(parts):
                        if "mb" in p.lower() or "gb" in p.lower():
                            val = float(parts[i - 1]) if i > 0 else 0
                            gpu_data["vram_gb"] = round(val / 1024, 2) if "mb" in p.lower() else val
                            break
                except (ValueError, IndexError):
                    pass
            if "card" in line_lower and "gpu" in line_lower:
                gpu_data["model"] = line.split(":")[-1].strip() if ":" in line else line

    # Fallback: Windows - try nvidia-smi first (common)
    if not gpu_data["rocm_visible"]:
        nvidia = run_cmd("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits 2>nul" if sys.platform == "win32" else "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits 2>/dev/null")
        if nvidia and nvidia != "Not Available":
            parts = nvidia.split(",")
            if len(parts) >= 2:
                gpu_data["model"] = parts[0].strip()
                try:
                    mem_mib = float(parts[1].strip().split()[0])
                    gpu_data["vram_gb"] = round(mem_mib / 1024, 2)  # nvidia-smi returns MiB
                except (ValueError, IndexError):
                    pass
                gpu_data["vendor"] = "NVIDIA"

    # Fallback: Windows wmic for basic GPU info (AMD, Intel, etc.)
    if gpu_data["model"] == "Unknown" and sys.platform == "win32":
        wmic = run_cmd('wmic path win32_VideoController get name,AdapterRAM 2>nul')
        if wmic and wmic != "Not Available":
            lines = [l.strip() for l in wmic.split("\n") if l.strip()]
            for line in lines[1:]:
                tokens = line.split(None, 1)
                if len(tokens) >= 2:
                    try:
                        vram_bytes = int(tokens[0])
                        if 0 < vram_bytes < 1e15:
                            gpu_data["vram_gb"] = round(vram_bytes / (1024**3), 2)
                        gpu_data["model"] = tokens[1].strip()
                    except ValueError:
                        try:
                            vram_bytes = int(tokens[1])
                            if 0 < vram_bytes < 1e15:
                                gpu_data["vram_gb"] = round(vram_bytes / (1024**3), 2)
                            gpu_data["model"] = tokens[0].strip()
                        except (ValueError, IndexError):
                            gpu_data["model"] = line.strip()
                elif len(tokens) == 1 and not tokens[0].isdigit():
                    gpu_data["model"] = tokens[0].strip()
                if gpu_data["model"]:
                    break
            model_lower = gpu_data["model"].lower()
            if "amd" in model_lower or "radeon" in model_lower:
                gpu_data["vendor"] = "AMD"
            elif "nvidia" in model_lower:
                gpu_data["vendor"] = "NVIDIA"
            elif "intel" in model_lower:
                gpu_data["vendor"] = "Intel"

    # Fallback: PowerShell (more reliable on modern Windows)
    if gpu_data["model"] == "Unknown" and sys.platform == "win32":
        ps = run_cmd('powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM | ConvertTo-Json" 2>nul')
        if ps and ps != "Not Available" and "Name" in ps:
            try:
                import json as _json
                out = _json.loads(ps)
                if isinstance(out, list) and len(out) > 0:
                    out = out[0]
                name = out.get("Name") or out.get("name")
                ram = out.get("AdapterRAM") or out.get("adapterRAM")
                if name:
                    gpu_data["model"] = str(name).strip()
                if ram and int(ram) > 0:
                    gpu_data["vram_gb"] = round(int(ram) / (1024**3), 2)
            except Exception:
                pass

    return gpu_data


def get_rocm_info() -> dict:
    """Detect ROCm availability and HIP support."""
    rocm_data = {
        "available": False,
        "rocminfo": "",
        "rocm_smi": "",
        "hip_available": False,
    }

    rocminfo = run_cmd("rocminfo 2>nul" if sys.platform == "win32" else "rocminfo 2>/dev/null")
    if rocminfo and rocminfo != "Not Available":
        rocm_data["available"] = True
        rocm_data["rocminfo"] = rocminfo[:2000]  # Truncate for JSON

    rocm_smi = run_cmd("rocm-smi 2>nul" if sys.platform == "win32" else "rocm-smi 2>/dev/null")
    if rocm_smi and rocm_smi != "Not Available":
        rocm_data["rocm_smi"] = rocm_smi[:1000]

    # HIP availability - check for hip runtime
    hip_check = run_cmd("hipconfig --full 2>nul" if sys.platform == "win32" else "hipconfig --full 2>/dev/null")
    rocm_data["hip_available"] = hip_check != "Not Available" and "HIP_PATH" in hip_check

    return rocm_data


def get_cpu_ram() -> dict:
    """Get CPU and RAM info using psutil or fallbacks."""
    data = {
        "cpu_model": "",
        "cpu_cores": 0,
        "cpu_threads": 0,
        "ram_gb": 0,
        "swap_gb": 0,
        "platform": platform.system(),
        "machine": platform.machine(),
    }

    if psutil:
        data["cpu_cores"] = psutil.cpu_count(logical=False) or 0
        data["cpu_threads"] = psutil.cpu_count() or 0
        data["ram_gb"] = round(psutil.virtual_memory().total / (1024**3), 2)
        data["swap_gb"] = round(psutil.swap_memory().total / (1024**3), 2)
    else:
        # Fallback for Windows
        if sys.platform == "win32":
            cpu = run_cmd("wmic cpu get NumberOfCores,NumberOfLogicalProcessors 2>nul")
            if cpu and cpu != "Not Available":
                lines = [l.strip() for l in cpu.split("\n") if l.strip()]
                if len(lines) >= 2:
                    parts = lines[1].split()
                    if len(parts) >= 2:
                        data["cpu_cores"] = int(parts[0])
                        data["cpu_threads"] = int(parts[1])
            mem = run_cmd("wmic OS get TotalVisibleMemorySize 2>nul")
            if mem and mem != "Not Available":
                lines = [l.strip() for l in mem.split("\n") if l.strip() and l.strip().isdigit()]
                if lines:
                    data["ram_gb"] = round(int(lines[0]) / 1024 / 1024, 2)

    # CPU model (Windows: PowerShell first, then wmic; Linux: /proc/cpuinfo)
    if sys.platform == "win32":
        # PowerShell is more reliable on modern Windows (WMIC deprecated)
        ps_cpu = run_cmd(
            'powershell -NoProfile -Command "(Get-CimInstance Win32_Processor).Name" 2>nul'
        )
        if ps_cpu and ps_cpu != "Not Available":
            data["cpu_model"] = ps_cpu.strip()
        else:
            cpu_name = run_cmd('wmic cpu get name 2>nul')
            if cpu_name and cpu_name != "Not Available":
                lines = [l.strip() for l in cpu_name.split("\n") if l.strip() and "name" not in l.lower()]
                if lines:
                    data["cpu_model"] = lines[0].strip()
    else:
        try:
            with open("/proc/cpuinfo", "r") as f:
                for line in f:
                    if line.startswith("model name"):
                        data["cpu_model"] = line.split(":", 1)[1].strip()
                        break
        except Exception:
            pass

    return data


def detect_all() -> dict:
    """Run full hardware detection and return structured JSON."""
    return {
        "gpu": get_gpu_info(),
        "rocm": get_rocm_info(),
        "system": get_cpu_ram(),
    }


if __name__ == "__main__":
    data = detect_all()
    print(json.dumps(data, indent=2))
