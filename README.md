# LLM Navigator AMD

**Hardware-aware LLM recommendation and configuration generator for AMD devices.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## Overview

LLM Navigator is an **Electron desktop application** that turns AMD hardware into a frictionless AI workstation. It automatically detects your system specs (GPU, VRAM, ROCm, CPU, RAM), recommends compatible Large Language Models (LLMs), generates ROCm-optimized launch configurations, and provides an AI chat assistant for AMD/ROCm setup guidance.

### Key Capabilities

| Capability | Description |
|------------|--------------|
| **Automatic Hardware Detection** | Detects GPU model, VRAM, ROCm availability, CPU, and RAM via `rocm-smi`, `nvidia-smi`, or Windows WMIC |
| **Hardware-Aware Compatibility Engine** | Scores models (0–100) based on VRAM, ROCm support, and system constraints |
| **Intelligent Model Recommendations** | Curated AMD-verified models + live Hugging Face results, ranked by suitability |
| **ROCm-Optimized Config Generation** | Produces launch scripts (`.bat`/`.sh`) with `ngl` layers, context length, and env vars |
| **Exa-Powered Search** | Search for AMD-compatible models and ROCm guides (requires `EXA_API_KEY`) |
| **AI Chat Assistant** | Groq-powered Q&A about AMD, ROCm, and running LLMs locally (requires `GROQ_API_KEY`) |

---

## Architecture Diagram

The system follows a **layered modular architecture** separating UI, orchestration, core logic, and external services.

![Overall Architecture](image.png)

### Layer Responsibilities

| Layer | Components | Responsibility |
|-------|------------|----------------|
| **Presentation** | Electron renderer, auth UI | User interface, hardware summary, model cards, config preview, chat |
| **Orchestration** | Main process, preload | IPC routing, Python subprocess spawning, env loading, protocol handling |
| **Core** | `engine.py`, `hardware_detector`, `compatibility_engine`, `config_generator` | Hardware detection, compatibility scoring, config generation |
| **External** | Exa, Groq, Hugging Face | Model search, AI chat, model metadata |
| **Output** | Scripts, config | Launch scripts and runtime configuration |

---

## Interaction Diagram

End-to-end user flow from hardware scan to model execution.
![Sequence Diagram](image-1.png)
```mermaid
sequenceDiagram
    participant User
    participant Renderer
    participant Main
    participant Python
    participant HW as hardware_detector
    participant Compat as compatibility_engine
    participant Config as config_generator
    participant Exa
    participant Groq

    User->>Renderer: Click "Scan Hardware"
    Renderer->>Main: hardware:detect
    Main->>Python: engine.py detect
    Python->>HW: detect_all()
    HW->>HW: rocm-smi / nvidia-smi / wmic
    HW-->>Python: {gpu, rocm, system}
    Python-->>Main: JSON
    Main-->>Renderer: hardware data
    Renderer-->>User: Display GPU, VRAM, ROCm, CPU, RAM

    User->>Renderer: Click "Get Recommendations"
    Renderer->>Main: hardware:recommend (hardware JSON)
    Main->>Python: engine.py recommend
    Python->>Compat: get_recommendations(hw)
    Compat->>Compat: compute_suitability_score()
    Compat-->>Python: ranked models
    Python-->>Main: recommendations JSON
    Main-->>Renderer: model list
    Renderer-->>User: Model cards with scores

    User->>Renderer: Select model, Click "Generate Config"
    Renderer->>Main: config:generate (model JSON)
    Main->>Python: engine.py config
    Python->>Config: generate_config() + generate_shell_script()
    Config-->>Python: config + script content
    Python-->>Main: config JSON
    Main-->>Renderer: config + shell_script_content
    Renderer-->>User: Config preview, launch command

    User->>Renderer: Click "Run"
    Renderer->>Main: script:write (content)
    Main->>Main: fs.writeFileSync(scripts/run_*.bat)
    Renderer->>Main: shell:run (scriptPath, cwd)
    Main->>Main: spawn(cmd, [scriptPath])
    Main-->>Renderer: shell:output (stream)
    Renderer-->>User: Live terminal output

    Note over User,Groq: Optional: Exa search & AI chat
    User->>Renderer: Search models / Ask question
    Renderer->>Main: exa:search / chat:ask
    Main->>Exa: POST /search
    Main->>Python: engine.py chat (Exa results as context)
    Python->>Groq: chat completion
    Groq-->>Python: answer
    Python-->>Main: answer + sources
    Main-->>Renderer: chat response
    Renderer-->>User: Answer with source links
```

### Flow Summary

1. **Scan** → Python `hardware_detector` runs `rocm-smi` / `nvidia-smi` / `wmic` → returns GPU, VRAM, ROCm, CPU, RAM.
2. **Recommend** → Python `compatibility_engine` scores curated + HF models against hardware → returns top N ranked by suitability.
3. **Config** → Python `config_generator` produces launch command, env vars, and shell script content.
4. **Run** → Main process writes script to `scripts/`, spawns shell, streams output to renderer.
5. **Search/Chat** → Main calls Exa API; Python engine uses Exa results as context for Groq chat.

---

## Project Structure

```
LLM Navigator AMD/
├── auth-app/                 # Next.js + Clerk (optional auth)
│   ├── src/app/              # Pages, layout, middleware
│   └── ...
├── python/                   # Core backend
│   ├── engine.py             # Single entry point: detect, recommend, config, chat
│   ├── hardware_detector.py  # GPU, ROCm, CPU, RAM detection
│   ├── compatibility_engine.py  # Suitability scoring, model ranking
│   ├── config_generator.py   # Launch config + shell script generation
│   ├── exa_client.py        # Exa API client (model search)
│   ├── groq_client.py       # Groq API client (chat)
│   └── hf_models.py         # Hugging Face model metadata
├── src/
│   ├── main/main.js         # Electron main: IPC, Python spawn, Exa, auth
│   ├── main/preload.js      # IPC bridge (contextBridge)
│   └── renderer/            # UI: index.html, app.js, auth.html, styles.css
├── scripts/                 # Generated run scripts + llama.cpp
│   ├── run_mistral.bat
│   └── run_mistral.sh
├── .env.example             # Template for API keys
└── package.json
```

---

## Environment Setup

### Required Environment Variables

Create a `.env` file in the project root (never commit it). Copy from `.env.example`:

```bash
cp .env.example .env
```

| Variable | Description | Where to Get |
|----------|-------------|--------------|
| `EXA_API_KEY` | Exa AI search API | [dashboard.exa.ai](https://dashboard.exa.ai/api-keys) |
| `GROQ_API_KEY` | Groq inference API | [console.groq.com](https://console.groq.com/keys) |
| `HF_TOKEN` | Hugging Face (optional) | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) |

### Auth App (auth-app/)

For the Next.js auth app, create `.env.local` from `.env.local.example`:

```bash
cd auth-app && cp .env.local.example .env.local
```

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Clerk public key |
| `CLERK_SECRET_KEY` | Clerk secret key |
| `NEXT_PUBLIC_CLERK_SIGN_IN_FORCE_REDIRECT_URL` | Sign-in redirect URL |
| `NEXT_PUBLIC_CLERK_SIGN_UP_FORCE_REDIRECT_URL` | Sign-up redirect URL |

---

## What Is Gitignored (Environment & Secrets)

The `.gitignore` ensures **no environment files or virtual environments are committed**:

- **Never committed:** `.env`, `.env.local`, `.env.*`, `node_modules/`, `venv/`, `.venv/`, `dist/`, `__pycache__/`
- **Tracked as templates:** `.env.example`, `.env*.example`

---

## Installation

### Prerequisites

- Node.js 18+
- Python 3.10+
- npm or yarn

### Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/SpandanM110/LLM-Navigator.git
   cd LLM-Navigator
   ```

2. **Install root dependencies**
   ```bash
   npm install
   ```

3. **Set up Python (for backend)**
   ```bash
   cd python
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   # source .venv/bin/activate  # macOS/Linux
   pip install -r requirements.txt
   cd ..
   ```

4. **Install auth app dependencies**
   ```bash
   cd auth-app && npm install && cd ..
   ```

5. **Create environment files**
   - Copy `.env.example` → `.env` (root)
   - Copy `auth-app/.env.local.example` → `auth-app/.env.local`

---

## Development

```bash
# Run Electron app
npm run dev

# Run auth app (Next.js) - optional
cd auth-app && npm run dev
```

---

## Build

```bash
# Build for current platform
npm run build

# Build Windows installer
npm run build:win
```

---

## AMD Products Used

| Product | Usage |
|---------|-------|
| **ROCm** | GPU compute platform; detection via `rocm-smi`, `rocminfo` |
| **AMD Radeon GPUs** | Target hardware for inference; VRAM drives model selection |
| **HIP Runtime** | Heterogeneous compute; compatibility with PyTorch ROCm build |
| **llama.cpp (ROCm)** | Primary runtime for GGUF models; config generator outputs launch args |

---

## Security Notes

- **Never** commit `.env`, `.env.local`, or any file containing API keys.
- Use `.env.example` files as templates with placeholder values only.
- Rotate keys if they are ever exposed.

---

## License

MIT © 2026 Spandan Mukherjee
