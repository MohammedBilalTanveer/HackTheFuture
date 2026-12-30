# Production verification checklist

Run this after each deploy and fill in the date and result. A local test is not a production
test.

## Status of the comprehensive upgrade (29 Dec 2026)

- **Deployed** as commit `3671fa1` on 29 Dec 2026. Render applied migration `0002_hardening` at
  startup (the health check reports the database connected). For future migrations on a paid
  database, take a backup first; the free one has none.
- Done below: CI, deploys, health, CORS for the passcode header, and the collaboration and
  import checks via the API (sample only). Still to do by hand: the browser checks, the two
  live-AI checks, the smoke script and the database decision.
- No new environment variables are required. Optional: `RETENTION_INTERVAL_MINUTES` (default
  60).

## After merging to `main`

### CI and deploys

- [x] GitHub Actions on `main`: backend (including the PostgreSQL hardening tests), frontend,
      e2e and audit all pass.
- [x] Vercel shows the deployment for the commit; Render shows "Live" for the commit.

### API

- [x] `GET /health/ready` → `status ok`, `providers_configured: 2`, `signing: configured`,
      `collaboration: true`.
- [ ] Render → Environment has `TRUSTED_PROXY_HOPS=1` (the service was created by hand, so
      `render.yaml` values were not applied). Without it the startup log shows a
      `TRUSTED_PROXY_HOPS=0 in production` warning.
- [ ] Render logs show `0002_hardening` applied, with no errors.
- [ ] GitHub → Actions → **Keep API warm** shows scheduled runs succeeding every ~10 minutes
  (it starts only once `keep-warm.yml` is on `main`; **Run workflow** triggers one by hand).
- [ ] Optional, more reliable: a free outside monitor (UptimeRobot or cron-job.org) pinging
  `https://hackthefuture-ds6l.onrender.com/health/live` every 5 minutes.
- [ ] With JavaScript turned off, the live start page shows the BriefReady summary, not a blank page.
- [ ] `python scripts/smoke_check.py --frontend https://hack-the-future-alpha.vercel.app --api
      https://hackthefuture-ds6l.onrender.com` → 20/20 (sample only, no AI cost).
- [x] CORS: an `OPTIONS` request from the site's origin with header `x-review-passcode` is
      allowed.

### Frontend (browser, private window)

- [ ] No console or CSP errors on the start screen, workspace, Ripple (including 3D), History
      and Client review.
- [ ] 375 px and 1440 px: no horizontal scroll.
- [ ] History → **Export project** downloads a `briefready-project-<date>.json` file; **Import project** in a
      new private window shows the preview and restores the workspace.

### Live product flows (each costs one or two AI calls)

- [ ] Gemini: analyse the adversarial request in `docs/DEMO.md`. No budget or payment gateway is
      confirmed, and payment is an Exclusion.
- [ ] OpenAI: analyse the sample request, then Compare with the sample reply → accept one →
      Apply → Undo.
- [ ] A request mentioning "Android app" shows the "What BriefReady could not check" notice.

### Collaboration (sample state, no AI calls)

- [x] (API, 29 Dec 2026) Share → invite **with a passcode** → private window: the passcode prompt appears; a wrong
      passcode is refused; the right one opens the review; an answer is sent.
- [x] (API) Owner sees the answer and the passcode failure in the activity log.
- [ ] Revoke → the client page says the link is withdrawn.
- [x] Delete the workspace.

### Database

- [ ] Confirm whether the database is still the free one. If it is, plan the move in
      `DATABASE_OPERATIONS.md` before relying on shared reviews.
- [ ] Paid database: backups are on, and one restore test has been done and recorded.

## Record

| Date | Commit | Result | By |
|---|---|---|---|
| 29 Dec 2026 | `3671fa1` | CI 4/4, health ok, live API checks 13/13 (sample only); browser, live-AI and smoke-script items not yet run | Claude Code session |
| 29 Dec 2026 | `8231a90` | Frontend-only: CI 4/4 (22 browser tests), Vercel deployed, health unchanged; browser checks on the live site not yet run | Claude Code session |
| 29 Dec 2026 | `87654f1` | Refactor (no behaviour change): CI 4/4, Vercel deployed, health ok, live sharing check 5/5 (sample only) | Claude Code session |
| 29 Dec 2026 | `4e744eb` | Third review: CI 4/4, Vercel deployed, API HSTS seen live, health ok, sharing check 5/5 (sample only); site HSTS not checked from here | Claude Code session |
| 29 Dec 2026 | `25bfdb4` | Fourth review: CI 4/4, Vercel deployed, live lockout check 10 × 401 + 4 × 423 (sample only), health ok; owner-link field not checked live | Claude Code session |
| 29 Dec 2026 | `50a64cf` | README images and PDF only: CI 4/4, Vercel deployed. Live Gemini analysis of the sample request through the deployed API passed twice (13 and 14 findings); the Gemini adversarial check and the OpenAI check above are still open | Claude Code session |
| 29 Dec 2026 | `b48ab8e` | Fifth review: CI 4/4, Vercel deployed, health ok; new build and `TRUSTED_PROXY_HOPS` on Render not verifiable from here (owner to check) | Claude Code session |
| 29 Dec 2026 | `e804f7a` | Sixth review: CI 4/4, Vercel deployed, live `/docs` and `/openapi.json` 404, health ok; `TRUSTED_PROXY_HOPS` still to check | Claude Code session |
| 30 Dec 2026 | `4178e41` | Seventh review: CI 4/4, Vercel deployed, health ok; live `robots.txt`, caching and Lighthouse not checked from here; `TRUSTED_PROXY_HOPS` still to check | Claude Code session |
| 30 Dec 2026 | `808691b` | `.gitignore` only (private submission files kept out of git): CI passed, Vercel deployed, health ok; no product change | Claude Code session |
| 30 Dec 2026 | `48d912b` | Keep-warm ping and static page summary: CI 4/4, Vercel deployed, keep-warm run by hand HTTP 200 in 1.2 s, health ok; scheduled runs and the live page summary still to check | Claude Code session |
