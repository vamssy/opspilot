# Deployment Guide

The live demo runs on three free/cheap services:

| Piece | Service | Cost |
| --- | --- | --- |
| Database (Postgres + pgvector) | **Neon** | Free |
| Backend (FastAPI + WebSocket + scheduler) | **Railway** | ~$5/mo |
| Frontend (Next.js) | **Vercel** | Free |

The repo is already deploy-ready: a backend `Dockerfile`, `railway.json`, SSL-aware
DB handling for Neon, and `SEED_ON_START` to populate the KB + demo data on first
boot. The demo runs on the **mock LLM** by default (no key, no rate limits).

Do the three steps in order. Each says exactly what to click and what to copy.

---

## 1. Database — Neon (free)

1. Go to <https://neon.tech> → **Sign up** (use GitHub).
2. **Create project** → name it `sme-agent`, region closest to you. Click create.
3. On the project dashboard, find **Connection string** (the "psql"/"Connection
   Details" box). Copy the URI. It looks like:
   ```
   postgresql://USER:PASSWORD@ep-xxxx.REGION.aws.neon.tech/neondb?sslmode=require
   ```
4. **Convert the scheme** to async by replacing `postgresql://` with
   `postgresql+asyncpg://`. Keep the rest the same. This is your `DATABASE_URL`:
   ```
   postgresql+asyncpg://USER:PASSWORD@ep-xxxx.REGION.aws.neon.tech/neondb?sslmode=require
   ```
   (The app strips the `sslmode`/`channel_binding` params automatically and enables
   TLS — you don't need to touch them.)

✅ **Save that `DATABASE_URL`** — you'll paste it into Railway next.

---

## 2. Backend — Railway (~$5/mo)

1. Go to <https://railway.app> → **Login** with GitHub.
2. **New Project → Deploy from GitHub repo** → pick `vamssy/sme-ops-agent`.
   (Authorize Railway to see the repo if prompted.)
3. Railway reads `railway.json` and builds with `apps/api/Dockerfile`. The first
   build takes a few minutes.
4. Open the service → **Variables** tab → add:
   | Name | Value |
   | --- | --- |
   | `DATABASE_URL` | the `postgresql+asyncpg://…` from Neon (step 1.4) |
   | `LLM_PROVIDER` | `mock` |
   | `SEED_ON_START` | `true` |
   | `CORS_ORIGINS` | `*` *(temporary — we tighten it in step 3.5)* |
   *(`PORT` is provided by Railway automatically — don't set it.)*
5. **Settings → Networking → Generate Domain**. You'll get a URL like
   `https://sme-ops-agent-production.up.railway.app`.
6. Visit `https://<that-domain>/health` — you should see
   `{"status":"ok",...,"llm_provider":"mock"}`. On first boot it runs migrations
   and seeds the KB + demo data.

✅ **Save the Railway domain** — the frontend needs it.

---

## 3. Frontend — Vercel (free)

1. Go to <https://vercel.com> → **Sign up** with GitHub → **Add New… → Project**
   → import `vamssy/sme-ops-agent`.
2. **Root Directory:** click **Edit** and set it to `apps/web`.
3. Framework preset should auto-detect **Next.js**. Leave build settings default.
4. **Environment Variables** — add two (Production):
   | Name | Value |
   | --- | --- |
   | `API_BASE_URL` | `https://<your-railway-domain>` |
   | `NEXT_PUBLIC_WS_URL` | `wss://<your-railway-domain>` (note: `wss`, not `https`) |
5. **Deploy.** You'll get a URL like `https://sme-ops-agent.vercel.app`.
6. Go **back to Railway → Variables** and set `CORS_ORIGINS` to your exact Vercel
   URL (e.g. `https://sme-ops-agent.vercel.app`), then redeploy the backend.

---

## 4. Verify

- Open `https://<your-vercel-app>/chat` and send: *"Looking to rent a 2BR in
  Marina under 150k"* then *"My name is Sara"*. You should get replies and a lead.
- Open `/dashboard` — tiles, conversations, leads, the eval-quality panel.
- Ask a pricing question (*"What's the commission on a rental?"*) → grounded answer.

## Notes

- **Custom domain:** add one in Vercel (frontend) and/or Railway (backend) later.
- **Cost guard:** the public demo uses the mock LLM, so it can't run up an LLM
  bill. To show the real Groq model, set `LLM_PROVIDER=groq` + `LLM_API_KEY` on
  Railway (mind the free-tier daily token cap).
- **Auto-deploy:** every push to `main` redeploys both Railway and Vercel.
