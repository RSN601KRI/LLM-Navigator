# LLM Navigator AMD

Hardware-aware LLM recommendation and configuration generator for AMD devices.

---

## Overview

LLM Navigator is an Electron desktop application that helps users discover, compare, and configure Large Language Models (LLMs) optimized for AMD hardware. It combines a Python backend for model analysis with a modern Electron frontend.

---

## Project Structure

```
LLM Navigator AMD/
├── auth-app/          # Next.js authentication app (Clerk)
├── python/            # Python backend & model logic
├── src/               # Electron main process & renderer
├── scripts/           # Build & utility scripts
└── dist/              # Build output (gitignored)
```

---

## Environment Setup

### Required Environment Variables

Create a `.env` file in the project root (never commit this file). Copy from `.env.example`:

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

The `.gitignore` is configured so that **no environment files or virtual environments are ever committed**:

### Environment Files (Never Committed)

- `.env` – Main env file with API keys
- `.env.local` – Local overrides
- `.env.development`, `.env.production`, `.env.test`, etc.
- `.envrc` – direnv config
- Any `*.env` or `*.local` files

**Only** `.env.example` and `.env*.example` are tracked as templates.

### Virtual Environments (Never Committed)

- `.venv/`, `venv/`, `env/` – Python virtual environments
- `node_modules/` – Node dependencies
- `__pycache__/`, `*.pyc` – Python bytecode

### Build Artifacts (Never Committed)

- `dist/`, `out/`, `build/`, `.next/`
- `*.log` files

---

## Installation

### Prerequisites

- Node.js 18+
- Python 3.10+
- npm or yarn

### Steps

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd "LLM Navigator AMD"
   ```

2. **Install root dependencies**
   ```bash
   npm install
   ```

3. **Set up Python (optional, for backend)**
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

# Run auth app (Next.js)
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

## Security Notes

- **Never** commit `.env`, `.env.local`, or any file containing API keys.
- Use `.env.example` files as templates with placeholder values only.
- Rotate keys if they are ever exposed.

---

## License

MIT
