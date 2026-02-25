# LLM Navigator Auth App

Next.js app with Clerk for browser-based sign-in. Syncs session back to the Electron app via `llmnavigator://auth` custom protocol.

## Setup

1. Copy the env template:
   ```bash
   cp .env.local.example .env.local
   ```

2. Add your Clerk keys to `.env.local`:
   - Get keys from [Clerk Dashboard → API Keys](https://dashboard.clerk.com/last-active?path=api-keys)
   - `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` — Publishable key (safe for client)
   - `CLERK_SECRET_KEY` — Secret key (server-only, never expose)

3. Redirect URLs (for dev, use localhost):
   - `NEXT_PUBLIC_CLERK_SIGN_IN_FORCE_REDIRECT_URL=http://localhost:3001/auth/callback`
   - `NEXT_PUBLIC_CLERK_SIGN_UP_FORCE_REDIRECT_URL=http://localhost:3001/auth/callback`

   For production, replace with your deployed URL (e.g. `https://your-auth.vercel.app/auth/callback`).

## Run

```bash
npm install
npm run dev
```

Runs on port 3001. The Electron app opens `http://localhost:3001/sign-in` for auth.
