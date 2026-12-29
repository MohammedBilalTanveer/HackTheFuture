# Project profiles

| Profile | Status | What it covers |
|---|---|---|
| `web-v1` | **Supported** | Brochure sites, small shops, booking and portfolio sites, simple web apps: 6 fields, 12 checklist items, question templates, a 15-activity Decision Ripple map, 38 benchmark cases |
| `mobile-v1` | **Planned, not supported** | Android/iOS apps |
| `ecommerce-v1` | **Planned, not supported** | Full online shops |
| Mixed requests | **Warned, not supported** | e.g. a website plus a mobile app |

## What happens with a request outside `web-v1`

BriefReady never switches profile on its own or applies the website checklist silently.

- A request that mentions a mobile app (Android, iOS, app store, push notifications) gets the
  warning "This request mentions a mobile app". It names the topics that are not checked:
  app-store release, devices, offline use, permissions and notifications.
- A request with two or more shop terms (cart, checkout, shipping, refunds, stock, taxes,
  discounts…) gets "This looks like an online shop". Shop topics are not on the checklist, so
  a missing answer there is not flagged.
- The website analysis still runs, and everything it confirms is still backed by quotes. The
  warning tells the user what the result does *not* cover.

These warnings come from keyword rules (`backend/app/services/request_check.py`, tests in
`backend/tests/unit/test_request_check.py`). They can miss a request or warn wrongly; they
never confirm anything.

## Why the extra profiles are not shipped

The `web-v1` checklist is used by 14 backend modules (prompt, candidate schema,
classification, readiness, questions, brief, Ripple, Scope Delta, collaboration) and by the
frontend labels. A supported profile needs every one of those to be profile-aware, plus its own:

1. checklist fields and items, with which are required;
2. question templates and vague-word rules;
3. a hand-written dependency map with a reason for each edge;
4. risk rules;
5. at least 30 hand-labelled benchmark cases, run against both providers.

Shipping a profile without all of that would show a checklist nobody has tested. The
framework (`backend/app/domain/profiles.py`) only lists profiles marked `supported`.

## Draft scope for the next profiles

These are the items each profile would check. They are a starting point for the work above,
not a feature.

**`mobile-v1`:** platforms (Android, iOS) and minimum versions; target devices and tablets;
sign-in and roles; main screens and navigation; push notifications; offline behaviour;
integrations and APIs; device permissions and privacy; app-store accounts and publication;
testing devices; release and update plan; acceptance criteria.

**`ecommerce-v1`:** product catalogue and categories; product details and variants; cart and
checkout; payment provider; delivery areas and shipping charges; stock tracking; order
management; discounts; taxes (e.g. GST); returns and refunds; admin roles; customer
notifications; acceptance criteria.

**Mixed requests:** a single primary profile chosen by the user, with the other part listed
as out of scope, is the simplest safe design. It is not implemented.
