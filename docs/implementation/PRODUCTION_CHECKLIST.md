# Production verification checklist

Run this after each deploy and fill in the date and result. A local test is not a production
test.

## Status of the comprehensive upgrade (29 Dec 2026)

- **Not deployed.** The work is on branch `main-m3xq32`. Vercel and Render deploy from `main`,
  and merging needs the owner's go-ahead.
- Production runs `53a6365`. Its checks are recorded in `docs/DEPLOYMENT.md`.
- On deploy, Render runs migration `0002_hardening` at startup (additive: new columns with
  defaults and a new table). Take a database backup first if the database is a paid one with
  backups. The free one has none.
- No new environment variables are required. Optional: `RETENTION_INTERVAL_MINUTES` (default
  60).

## After merging to `main`

### CI and deploys

- [ ] GitHub Actions on `main`: backend (including the PostgreSQL hardening tests), frontend,
      e2e and audit all pass.
- [ ] Vercel shows the deployment for the commit; Render shows "Live" for the commit.

### API

- [ ] `GET /health/ready` → `status ok`, `providers_configured: 2`, `signing: configured`,
      `collaboration: true`.
- [ ] Render logs show `0002_hardening` applied, with no errors.
- [ ] `python scripts/smoke_check.py --frontend https://hack-the-future-alpha.vercel.app --api
      https://hackthefuture-ds6l.onrender.com` → 20/20 (sample only, no AI cost).
- [ ] CORS: an `OPTIONS` request from the site's origin with header `x-review-passcode` is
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

- [ ] Share → invite **with a passcode** → private window: the passcode prompt appears; a wrong
      passcode is refused; the right one opens the review; an answer is sent.
- [ ] Owner sees the answer and the passcode failure in the activity log.
- [ ] Revoke → the client page says the link is withdrawn.
- [ ] Delete the workspace.

### Database

- [ ] Confirm whether the database is still the free one. If it is, plan the move in
      `DATABASE_OPERATIONS.md` before relying on shared reviews.
- [ ] Paid database: backups are on, and one restore test has been done and recorded.

## Record

| Date | Commit | Result | By |
|---|---|---|---|
| | | | |
