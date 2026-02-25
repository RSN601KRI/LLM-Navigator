# Commit & Push to GitHub

**Repository:** [https://github.com/SpandanM110/LLM-Navigator](https://github.com/SpandanM110/LLM-Navigator.git)

---

## Before You Start

1. **Remove API keys from `.env.example`** – Replace real keys with placeholders (e.g. `your_exa_api_key_here`) so secrets are never committed.
2. **Ensure you're logged into GitHub** – `git config user.name` and `git config user.email` should be set.

---

## Commands (Run in PowerShell)

Open PowerShell, navigate to the project, and run:

```powershell
cd "C:\Users\HP\Desktop\LLM Navigator AMD"

# 1. Initialize git (if not already a repo)
git init

# 2. Add the remote
git remote add origin https://github.com/SpandanM110/LLM-Navigator.git

# 3. Fetch existing content (gets your LICENSE from GitHub)
git fetch origin

# 4. Set main branch and pull to merge LICENSE
git branch -M main
git pull origin main --allow-unrelated-histories

# 5. Stage all files (.gitignore will exclude envs, node_modules, etc.)
git add .

# 6. Check what will be committed (optional)
git status

# 7. Commit
git commit -m "feat: AMD LLM Navigator - hardware-aware AI deployment for AMD GPUs"

# 8. Push to GitHub
git push -u origin main
```

---

## If the Repo Is Already Initialized

If you've already run `git init` and added the remote:

```powershell
cd "C:\Users\HP\Desktop\LLM Navigator AMD"
git add .
git status
git commit -m "feat: AMD LLM Navigator - hardware-aware AI deployment for AMD GPUs"
git push -u origin main
```

---

## If You Get "Updates Were Rejected"

The remote has commits you don't have (e.g. the LICENSE you added on GitHub). Pull first:

```powershell
git pull origin main --rebase
git push -u origin main
```

---

## What Gets Committed (via .gitignore)

| Included | Excluded |
|----------|----------|
| Source code (src/, python/, auth-app/) | `.env`, `.env.local` (secrets) |
| `.env.example`, `.env*.example` | `node_modules/`, `venv/`, `.venv/` |
| README, LICENSE, package.json | `dist/`, `build/`, `.next/` |
| Scripts, configs | `__pycache__/`, `*.log` |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `remote: Permission denied` | Check GitHub auth (SSH key or credential manager) |
| `fatal: not a git repository` | Run `git init` first |
| `Updates were rejected` | Run `git pull origin main --rebase` then push |
| Large files rejected | Ensure `dist/`, `node_modules/` are in `.gitignore` |
