# Deployment (Render + Vercel)

Status: **deployed 28 Dec 2026.** Frontend https://hack-the-future-alpha.vercel.app (Vercel) · API https://hackthefuture-ds6l.onrender.com (Render).
Both Gemini and OpenAI are configured; the production smoke test below passed.

## 1. Backend on Render

1. Render dashboard → **New → Blueprint** → connect `MohammedBilalTanveer/HackTheFuture`.
   `render.yaml` creates `briefready-api` (root `backend/`, Python 3.12.5).
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/health/ready`
2. Set secret environment variables (marked `sync: false`):
   - `GEMINI_API_KEY` and/or `OPENAI_API_KEY`
   - `CORS_ORIGINS` = the exact Vercel URL, e.g. `https://briefready.vercel.app`
     (add preview URLs only if you need them; never `*`).
3. Confirm `TRUSTED_PROXY_HOPS=1` so rate limits use the real client IP.
4. Open `https://<service>.onrender.com/health/ready` → `{"status":"ok","providers_configured":N}`.

Free instances sleep when idle; the first request can take ~30–60 s. Open the health URL a few
minutes before a demo. The frontend shows "server may be waking up — retry" on network errors.

## 2. Frontend on Vercel

1. Vercel → **Add New Project** → import the repository → **Root Directory: `frontend`**.
   `frontend/vercel.json` sets Vite, `npm ci`, `npm run build`, output `dist`, SPA rewrite and
   security headers.
2. Environment variable (public): `VITE_API_BASE_URL=https://<service>.onrender.com`.
   No API keys here.
3. Deploy. If you change the variable later, **redeploy** (Vite inlines it at build time).
4. Put the final Vercel URL into Render's `CORS_ORIGINS` and redeploy the backend.

## 3. Production smoke test (before submission)

1. Open the frontend URL in an **incognito** window: no login prompt, workspace visible.
2. Provider selector lists only configured providers.
3. Analyse the sample request with each configured provider; findings show verified quotes.
4. Browser DevTools → Network: no API key in any request, response or JS asset.
5. `GET /health/live` and `/health/ready` work.
6. Over-limit input (3,001 chars) is blocked; rapid repeated analyses eventually return 429.
7. Copy Brief / Checklist / Questions work over HTTPS.
8. Compare the sample reply; accept one change; apply; undo.
9. Check a 375 px mobile width and keyboard-only navigation (Tab, arrow keys in tabs).
10. Record the URLs in `README.md` and `docs/SUBMISSION.md`.

## Rollback

Render and Vercel both keep previous deploys: use **Rollback / Promote previous deployment**.
No database means no migrations to undo.
