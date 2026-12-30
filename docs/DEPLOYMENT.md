# Deployment (Render + Vercel)

Status: **the upgrade was deployed on 29 Dec 2026** (auto-deploy from `main`). Frontend:
https://hack-the-future-alpha.vercel.app (Vercel). API: https://hackthefuture-ds6l.onrender.com
(Render). Both Gemini and OpenAI are configured.

Latest deploy: commit `48d912b` (keep-warm ping and a static page summary for readers that do
not run JavaScript), deployed on 30 Dec 2026. Checks on that deploy:

- GitHub Actions on `main` (run 52782768773): all four jobs passed; Vercel: deployment succeeded;
- **Keep API warm** run by hand (workflow_dispatch): `/health/live` answered HTTP 200 in 1.2 s;
  no scheduled run had appeared yet when checked (GitHub can delay the first scheduled runs);
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- not checked from here: the summary in the live page's HTML (this session cannot reach Vercel;
  `static-page.test.ts` and a local browser check cover it), and `TRUSTED_PROXY_HOPS=1` on Render.

Earlier deploy: commit `808691b` (`.gitignore` only: keeps the private Round 2 submission
files in `submission-private/` out of git), deployed on 30 Dec 2026. GitHub Actions on `main`
passed and Vercel deployed; no product code changed, and `/health/ready` still returns
`{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`.

Earlier deploy: commit `4178e41` (seventh review, repeated until clean: workspace lazy-loaded,
`robots.txt`, API preconnect, immutable caching for `/assets/`, refactors), deployed on
30 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment succeeded;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- not checked from here: the live site's `robots.txt`, caching headers and Lighthouse scores
  (this session cannot reach Vercel; the scores in PERFORMANCE.md are from the same build served
  locally); the backend changes are internal refactors, so the serving build is not visible
  from outside; `TRUSTED_PROXY_HOPS=1` on Render.

Earlier deploy: commit `e804f7a` (sixth review: a main heading on message-only pages; API docs
and schema not served in production), deployed on 29 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment succeeded;
- the live API's `/docs` and `/openapi.json` now return 404 (they returned 200 before this
  deploy), which also shows Render serves the new build;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- not checked from here: the new headings on the live site (this session cannot reach Vercel;
  the GitHub frontend and browser tests cover them), and `TRUSTED_PROXY_HOPS=1` on Render.

Earlier deploy: commit `b48ab8e` (fifth review: saved data shape-checked, error boundary instead
of a blank page, startup warning when `TRUSTED_PROXY_HOPS` is unset), deployed on 29 Dec 2026.
Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment succeeded;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- not checked from here: the backend change is a log line only, so this session cannot see
  whether Render serves the new build; and whether `TRUSTED_PROXY_HOPS=1` is set on Render (the
  owner checks Render → Environment, or the startup log for the warning).

Earlier deploy: commit `25bfdb4` (fourth review: race-safe passcode lockout, owner-link field
kept out of form history and spell-check), deployed on 29 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment succeeded;
- live lockout check (sample provider, no AI calls): a passcode-protected link received 14 wrong
  guesses at once; exactly 10 were checked (401) and 4 were refused as locked (423). The old
  code checks all 14, so this also shows Render serves the new build. The test workspace was
  deleted;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- not checked from here: the owner-link field on the live site (this session cannot reach
  Vercel); the frontend test in CI covers it.

Live AI check after that deploy (commit `50a64cf` changed only the README images and PDF): the
built-in bakery request was analysed twice with **Gemini** through the deployed API, for the
README screenshots. Both runs succeeded and were labelled "Live analysis (Gemini)"; they gave 13
and 14 findings (normal AI variation), and in both the statements their quotes do not support
were held under Needs review, not confirmed. OpenAI was not re-run; the adversarial request in
`docs/DEMO.md` was not run.

Earlier deploy: commit `4e744eb` (third review: HTTPS-only header, owner page reads only the
current stored brief), deployed on 29 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment succeeded;
- the live API sends `Strict-Transport-Security: max-age=31536000; includeSubDomains`, which
  only this build adds, so Render is serving it;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- live sharing check with the sample provider: owner view, save version, version diff, client
  view and delete passed 5/5; the test workspace was deleted;
- not checked from here: the site's own HSTS header (this session cannot reach Vercel).
  `scripts/smoke_check.py` checks it when run from a machine that can.

Earlier deploy: commit `87654f1` (file-size refactor: every file at most 150 lines, review
fixes), deployed on 29 Dec 2026. Frontend and backend code changed; behaviour did not. Checks
on that deploy:

- GitHub Actions on `main`: all four jobs passed, including the collaboration tests from their
  new folder (`tests/integration/collab`) on PostgreSQL; Vercel: deployment succeeded;
- `/health/ready`:
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- live sharing check with the sample provider (no AI calls): owner view, save version, version
  diff, client view and delete all passed; the test workspace was deleted. The endpoints did
  not change, so this shows the live API works, not which build answered.

Earlier deploy: commit `8231a90` (start-screen polish, styled page scrollbar, Decision Ripple
table in its own scroll panel), deployed on 29 Dec 2026. Frontend-only change. Checks on that
deploy:

- GitHub Actions on `main`: all four jobs passed (22 browser tests, including the new table
  panel test); Vercel: deployment succeeded;
- the live API is unchanged: `/health/ready` still reports
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- the new layout was checked locally in Chromium at 375–1920 px before the merge, not yet by
  hand on the deployed site.

Earlier deploy: commit `3671fa1`, the comprehensive upgrade (benchmark, collaboration hardening,
project backup, accessibility fixes), deployed on 29 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed, including the collaboration and hardening tests
  on PostgreSQL; Vercel: deployment succeeded;
- `/health/ready`: `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`.
  `collaboration` now means the database connected and migration `0002_hardening` ran at startup;
- new features on the live API, with the sample provider only (no AI calls), 13/13 passed:
  - analysis responses carry the "could not check" notices;
  - importing an unchanged project file verifies every finding; a file with a tampered
    evidence token has that finding demoted;
  - a passcode-protected link refuses no passcode (`passcode_required`) and a wrong one
    (`passcode_incorrect`), opens with the right one, and the failed try appears in the
    owner's activity log;
  - a client reply to an older version is refused (409 `stale_version`); a reply to the
    current version is accepted;
  - CORS allows the `X-Review-Passcode` header from the site;
  - the test workspace was deleted. One more test workspace (sample text only) was left by an
    interrupted run; it is deleted automatically after 30 days.
- not checked by hand in a browser on the deployed site yet (the remaining items in
  [implementation/PRODUCTION_CHECKLIST.md](implementation/PRODUCTION_CHECKLIST.md)).

Earlier deploy: commit `53a6365` (fixes from the second review: timeout errors kept, announcement
order, no CORS preflight on GET requests), deployed on 29 Dec 2026. Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment completed;
- frontend-only change; the live API is unchanged: `/health/ready` still reports
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}` and
  `/health/live` answers 200 for the site's origin.

Earlier deploy: commit `1e1553e` (the "server is waking up" screen), the same day. Checks on
that deploy:

- GitHub Actions on `main`: all four jobs passed; Vercel: deployment completed;
- the live API answers the wake screen's ping: `GET /health/live` returns `{"status":"ok"}` with
  `Access-Control-Allow-Origin: https://hack-the-future-alpha.vercel.app`, and the CORS preflight
  from the site returns 200;
- not yet seen against a sleeping production server (it appears only after ~15 minutes idle);
  tested with a simulated sleeping API in Vitest and Chromium.

Previous deploy: commit `d825b0e` (independent scroll panels and the review fixes), the same day.
Checks on that deploy:

- GitHub Actions on `main`: all four jobs passed (backend, frontend, browser + axe, audit);
- Vercel: deployment completed for the commit;
- the live API runs the new code: a malformed (non-ASCII) provenance token, which returned 500
  before the fix, now returns 200 with the finding sent to Needs review, and the response
  carries the security headers;
- the live API keeps the owner's private notes out of the client view: a shared workspace with
  a note showed it to the owner and not to the invited client (test workspace deleted);
- the live sharing flow still passes (share, review link, client answer, owner view, activity
  log, revoke, delete).

Checks on the first upgrade deploy (earlier the same day):

- `scripts/smoke_check.py`: 20/20;
- live Gemini analysis in the redesigned UI: passed;
- Decision Ripple 3D view renders under the production CSP, with no console errors.

- production settings completed on 29 Dec 2026: `WORKSPACE_SIGNING_SECRET`, `APP_ENV=production`
  and a Render PostgreSQL `DATABASE_URL` were added in Render → Environment (the service was
  created by hand, so the Blueprint values had not been applied);
- `/health/ready` now reports
  `{"status":"ok","providers_configured":2,"signing":"configured","collaboration":true}`;
- live client sharing on the deployed API: share → create review link → client opens it and
  answers → owner sees the answer and the activity log → revoke (link stops working) → delete
  (workspace gone). The test workspace was deleted afterwards.

Render's free PostgreSQL expires after a fixed period. When it does, `/health/ready` shows
`"collaboration":false` and sharing is switched off (the rest of the app keeps working) until a
new `DATABASE_URL` is set.

## 1. Backend on Render

1. Render dashboard → **New → Blueprint** → connect `MohammedBilalTanveer/HackTheFuture`.
   `render.yaml` creates `briefready-api` (root `backend/`, Python 3.12.5).
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/health/ready`
2. Set secret environment variables (marked `sync: false`):
   - `GEMINI_API_KEY` and/or `OPENAI_API_KEY`
   - `WORKSPACE_SIGNING_SECRET`: the Blueprint generates it. For a service created by hand,
     add one in **Environment** (32+ random characters, e.g. the output of
     `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Without it the API uses a
     random key per process, and workspaces must be re-analysed after every restart or sleep.
     Rotating it has the same effect once.
   - `CORS_ORIGINS` = the exact Vercel URL, e.g. `https://briefready.vercel.app`
     (add preview URLs only if you need them; never `*`).
3. Confirm `TRUSTED_PROXY_HOPS=1` so rate limits use the real client IP, and
   `LIVE_REQUESTS_PER_DAY` (default 300) as the deployment-wide cap on live AI requests.
4. `APP_ENV=production` (set by the Blueprint). With it, the API **refuses to start** without
   `WORKSPACE_SIGNING_SECRET`, so a missing key is caught at deploy time.
5. **Client collaboration (optional).** Create a PostgreSQL database (Render → New →
   PostgreSQL, or any managed Postgres) and set `DATABASE_URL` to its connection string
   (`postgres://…` is accepted). Migrations (`alembic`, `0001_collaboration`, `0002_hardening`)
   run automatically at startup and are idempotent; no manual step. If the database cannot be
   reached at startup, the API still starts, with collaboration off. Optional:
   `WORKSPACE_RETENTION_DAYS` (30), `INVITE_MAX_DAYS` (30), `COLLAB_RATE_PER_MINUTE` (60),
   `RETENTION_INTERVAL_MINUTES` (60). Backups, restore testing, key rotation and monitoring:
   [implementation/DATABASE_OPERATIONS.md](implementation/DATABASE_OPERATIONS.md).
   Without `DATABASE_URL`, everything else works and the Client review page explains that
   sharing is not enabled. Render's free PostgreSQL expires after a fixed period; use a paid
   or external database for anything longer than a demo.
6. Open `https://<service>.onrender.com/health/ready` →
   `{"status":"ok","providers_configured":N,"signing":"configured","collaboration":true|false}`.

Free instances sleep after about 15 minutes idle; the first request can then take ~30–60 s, and
tools that call the API at once (AI checkers, link previews) see failed requests while it wakes.
To avoid that, `.github/workflows/keep-warm.yml` pings `/health/live` every 10 minutes. It runs
only from the default branch (`main`), GitHub may delay scheduled runs, and it pauses after 60
days without repository activity; for more reliability add a free outside monitor (for example
UptimeRobot or cron-job.org, every 5 minutes) on the same URL, and check Render's current
free-tier terms. One always-on free service fits within Render's 750 free hours a month. The
complete fix is a paid instance, which never sleeps. Opening the health URL a minute before a
demo still helps if a ping was missed. Instead of an error, the frontend shows a "the server is waking up" screen (elapsed time,
steps, "Browse while it wakes up"); it pings `/health/live` every 3 s and continues by itself
once the server answers. It appears only if the server has not answered within 1.5 s, and offers
"Try again" after 2.5 minutes without an answer.

## 2. Frontend on Vercel

1. Vercel → **Add New Project** → import the repository → **Root Directory: `frontend`**.
   `frontend/vercel.json` sets Vite, `npm ci`, `npm run build`, output `dist`, SPA rewrite and
   security headers, including a Content Security Policy whose `connect-src` names the Render
   API origin. **If the API URL changes, update `connect-src` in `vercel.json` too**, or the
   browser will block every API call.
2. Environment variable (public): `VITE_API_BASE_URL=https://<service>.onrender.com`.
   No API keys here.
3. Deploy. If you change the variable later, **redeploy** (Vite inlines it at build time).
4. Put the final Vercel URL into Render's `CORS_ORIGINS` and redeploy the backend.

## 3. Production smoke test (before submission)

Automated part (free sample only, no provider spend):

```bash
python scripts/smoke_check.py --frontend https://hack-the-future-alpha.vercel.app \
  --api https://hackthefuture-ds6l.onrender.com
```

It checks frontend CSP and headers, API headers, CORS, keys absent from the bundle and
responses, provenance tokens, and that a forged confirmed finding stays out of the brief.
Then by hand:

1. Open the frontend URL in an **incognito** window: no login prompt, workspace visible.
2. Provider selector lists only configured providers.
3. Analyse the sample request with each configured provider; findings show verified quotes.
4. Browser DevTools → Network: no API key in any request, response or JS asset.
5. `GET /health/live` and `/health/ready` work; `signing` is `configured`.
6. Over-limit input (3,001 chars) is blocked; rapid repeated analyses eventually return 429.
7. Copy Brief / Checklist / Questions work over HTTPS.
8. Compare the sample reply; accept one change; apply; undo. DevTools console: no CSP errors.
9. Check a 375 px mobile width and keyboard-only navigation (Tab, arrow keys in tabs).
10. Open Decision Ripple (2D, Table, 3D) and Version history; if `DATABASE_URL` is set, share,
    create an invite, open it in another browser, answer, then revoke it.
11. Record the URLs in `README.md` and `docs/SUBMISSION.md`.

## Rollback

Render and Vercel both keep previous deploys: use **Rollback / Promote previous deployment**.
The only migration (`0001_collaboration`) creates new tables and never alters existing data,
so rolling the API back simply leaves those tables unused. To remove all collaboration data,
delete the database (or drop its five tables and `alembic_version`).
