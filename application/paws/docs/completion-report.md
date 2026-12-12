# SecondBowl — completion report (this implementation pass)

**Mode: BUILD ONLY.** Per instruction, no tests, builds, type checks or browser runs were executed in this pass. Static source verification was done: every changed Python file parses (AST), every changed TS/TSX file parses (TypeScript transpile, syntax diagnostics only), the Compose file is valid YAML. That is not a substitute for running the suite; see section H.

## A. Project understanding

SecondBowl is a platform for feeding shelter dogs in Kerala. A supporter picks a verified shelter, buys suitable food from a verified kitchen, the kitchen fulfils the order, the shelter confirms receipt and may share a feeding report, and the supporter sees the impact. Roles: supporter, shelter, kitchen (food provider), and staff (admin + operations). The product's core discipline is that related facts stay distinct: placed ≠ paid ≠ accepted ≠ delivered ≠ received ≠ feeding-reported, and no food is orderable without a human reviewer's approval under a signed-off criteria version.

## B. Actual architecture (verified from source)

Modular monolith: Django 5 + DRF serving a Next.js 16 / React 19 / TypeScript frontend, PostgreSQL (SQLite in dev), session auth with CSRF, no DRF routers — plain `APIView` classes with one shared paged envelope (`{results, total, offset, limit, next_offset}` from `core/pagination.py`).

- `api/` Django apps: `accounts` (register, login, settings, data export, deletion), `shelters` (public directory + member portal), `providers` (models) with `onboarding` (applications, listings, portal profiles), `food` (listings, reviews, criteria sign-off, the single `orderability()` rule), `orders` (state machine, services, payments/webhook, disputes), `receipts` (shelter receipt, feeding reports, evidence), `notifications` (in-app + queued email), `assets` (public/private media, local or S3), `platform_admin` (verification, review, operations), `core` (audit, roles, jobs, pagination, settings).
- Order states flow only through `orders/state_machine.py` via `Order.apply()`, which appends an `OrderEvent` and triggers notifications.
- Frontend: 50+ routes across supporter app, shelter portal, kitchen portal, admin area; shared `usePaged`/`useGet` hooks, `AdminPage`/`PortalPage` shells.

## C. Completed and connected (verified in source this pass)

The full supporter journey, both portal journeys, and the admin queues all have working backend endpoints and matching frontend pages. The dispute system is complete for all four perspectives (open with role-specific categories and photos, thread with messages, staff assignment/status/notes/resolve with refund integration). Notifications: paged list, categories, read/unread, per-category in-app and email preferences, bell count. Food safety: criteria sign-off with supersede/revocation, one `orderability()` rule behind public lists, detail pages, order creation, kitchen and admin views. Audit log, background jobs with health and run-now, account deletion with anonymisation.

## D. Partially completed

- Nothing was *run* in Phase 3, 3.1 or this pass: the existing backend tests predate Phase 3 and will need updating; frontend has had no `tsc`/`next build` since Phase 2.
- Real payment gateway, real email provider, S3 bucket: interfaces exist (webhook with signature verification, SMTP settings, S3Storage) but need credentials and testing.
- `web/e2e/` journeys predate the dispute and notification changes.

## E. Changes made in this pass

Backend (`api/`):
- `config/settings.py` — demo orders can no longer be re-enabled in production (`ALLOW_DEMO_ORDERS … and not PRODUCTION`, plus the production block still forces `False`); production refuses local-disk storage; `MEDIA_ROOT_DIR` for container volume mounts.
- `platform_admin/operations_views.py` — recording a new criteria sign-off supersedes the previous active one, so exactly one sign-off is ever active and revocation can never resurface an older version.
- `receipts/services.py` — removed unused import.
- `config/wsgi.py` (new) — gunicorn entry point.
- `core/management/commands/db_backup.py` (new) — backup/restore of database (SQLite or pg_dump/psql) plus both media trees.
- `requirements.txt` — psycopg, gunicorn, boto3 added.

Frontend (`web/`):
- Admin: `users`, `payments`, `audit` rewritten for the real paged responses; new `operations` page (jobs with run-now, email deliveries with retry, deletion requests).
- Supporter: `notifications` list rebuilt (paged results, categories, unread) + new `notifications/preferences` page; `orders/[ref]` report-problem form rewritten to `/orders/<ref>/disputes/` with role-appropriate categories and dispute-thread link; cart explains and blocks checkout when food ordering is closed.
- Portals: shelter order page got problem reporting; provider orders show dispute links; `provider/listings` uses real `listing_json` (orderable/ordering_reason, missing_info, photo moderation status, resubmit); `provider/profile` and `shelter/requirements` rewritten for change requests (pending/withdraw), last decision, private fields, photo status.
- New shared: `disputes` list, `disputes/[id]` thread, `DisputeMessageForm`, `lib/notifications.ts`.
- Public: responsive srcSet photos, demo labels on demo shelters/food.

Deployment: `api/Dockerfile`, `web/Dockerfile`, full `docker-compose.yml` (db, api, worker, web; healthcheck; media volumes), expanded `.env.example`, updated `.gitignore`.

Docs: `STATUS.md` rewritten to current state; `docs/deployment.md` (new); `docs/production-readiness.md` updated; `docs/secondbowl-build-status.md` marked historical.

## F. Remaining work, by priority

1. Run everything and fix fallout: `python -m pytest -q` (tests predate Phase 3), `tsc --noEmit`, `next build`, browser journeys for all four roles.
2. Update `api/tests/` and `web/e2e/` for Phase 3/3.1 (criteria sign-off, media, disputes, notifications, paged envelopes).
3. Real payment gateway integration and webhook testing; refund execution outside the test gateway.
4. Real email provider; verify retry/backoff behaviour.
5. Pilot onboarding guide and data-retention rules (docs exist partially in runbook/security docs).

## G. External requirements

Veterinarian or food-safety adviser to sign off the review criteria (superuser records it); legal review of privacy text, account deletion, fees/tax/refund policy; payment gateway merchant account + webhook secret; SMTP or email-provider credentials; S3-compatible bucket; hosting with TLS.

## H. Readiness estimates (by domain, not overall)

- Feature implementation: ~90% of the planned Phase 3.1 scope is now written; remaining is test-fixture repair and small polish (days, assuming test run surfaces no surprises).
- Frontend/backend integration: all known contract mismatches from STATUS.md are fixed; confirmation requires a build + browser pass (1–2 days).
- Security and correctness: strong by design (backend permission checks, one orderability rule, signed private URLs, append-only audit); the production demo-order and storage holes are closed. Unverified by execution.
- Deployment infrastructure: written (Dockerfiles, Compose, worker, backups); unverified until first `docker compose up` on real infrastructure.
- Production readiness: **not production-ready**. Blocked on: full test/type/build/browser verification, veterinary sign-off, real payment + email credentials, legal review.
