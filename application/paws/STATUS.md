# SecondBowl application status (2026-12-12)

## Design system integration (2026-12-12)

- `web/src/styles/sb.css` is the single design-system stylesheet (tokens, components, responsive rules, accessibility states). Remote Google Fonts `@import` rules were removed; fonts are self-hosted through `@fontsource` packages (Manrope, Montserrat).
- The unused Plus Jakarta Sans dependency was removed from `layout.tsx` and `package.json`. Run `npm install` once to refresh `package-lock.json`.
- All four role experiences use the shared shells: `Page` (supporter), `PortalPage` (shelter/kitchen), `AdminPage` (admin/operations).
- The design-system contract is documented in `../../design-and-prototype/docs/DESIGN_SYSTEM_IMPLEMENTED.md`.
- Verification: `tsc --noEmit` and `next build` (41 routes) passed in the development workspace after the redesign. Not run: backend pytest suite, Docker build/start, browser journeys, visual screenshot checks (the sandbox could not install a browser), restore drills.

---

# SecondBowl — current snapshot status (Phase 3.2 source corrections)

**Not production-ready.** This snapshot contains source changes for Phase 3.2. No tests, builds, type checks, browser checks, Docker startup or restore drills were run during that pass. Static source inspection is not runtime validation.

## Phase 3.2 changes in this snapshot

### Food eligibility and criteria sign-off
- `api/food/models.py`: `is_demo` is now an independent restriction. Demo-flagged listings must remain `DEMO_ONLY`; a demo listing cannot be treated as real approved food. Real approved listings must have `is_demo=False`. `eligible_listings()` mirrors those conditions in the public query.
- `api/shelters/views.py`: public food JSON derives its demo label from `FoodListing.is_demo`, not only the suitability status.
- `api/food/migrations/0009_criteria_signoff_active.py`: adds an explicit active sign-off field, migrates the latest unrevoked sign-off to active, and adds a conditional unique constraint allowing at most one active sign-off.
- `api/food/models.py`: `criteria_status()` only uses the explicit active record; old or revoked records never become active through fallback.
- `api/platform_admin/operations_views.py`: sign-off replacement occurs in a transaction, turns off the previous active row without representing supersession as revocation, and handles concurrent active-sign-off conflicts. Revocation deactivates the current record. History distinguishes active, superseded and revoked records.
- `web/src/app/admin/food/page.tsx`: sign-off history labels active, superseded and revoked records distinctly.

### Runtime and deployment configuration
- `web/Dockerfile`: carries `API_URL` into the final Next.js runtime stage as well as the build stage.
- `docker-compose.yml`: passes the internal API URL to the web runtime; adds an API healthcheck against `/api/v1/health/`; worker and web wait for the API to become healthy; adds a persistent `/backups` volume; requires an explicit PostgreSQL password variable.
- `api/Dockerfile`: installs PostgreSQL 16 client tools for backup/restore and provides `/backups` with app-user ownership. Its healthcheck marks the loopback probe secure to account for production HTTPS redirect; the trusted ingress proxy must overwrite `X-Forwarded-Proto`.
- `api/config/settings.py`: validates S3 bucket, public URL, region, credential-pair configuration and production HTTPS endpoint when S3 is selected. Production rejects placeholder/short Django secrets, SQLite, short/default PostgreSQL passwords, wildcard/localhost-only hosts, non-HTTPS CSRF origins and site/media URLs. It accepts loopback Host values for the container healthcheck while still requiring a real public hostname in configuration. If email is enabled in production, it requires SMTP credentials and a non-placeholder sender. Secret entropy still depends on generating the value securely outside the application.
- `api/assets/storage.py`: verification-document keys cannot be written or read through a public storage path; S3 client region resolution accepts both `S3_REGION` and `AWS_DEFAULT_REGION`, matching the deployment and backup configuration.

### Backup and recovery
- `api/core/management/commands/db_backup.py`: writes a versioned manifest and SHA-256 inventory; backs up SQLite or PostgreSQL; copies local public/private media or downloads current S3 `public/` and `private/` objects. In S3 mode it also preserves residual local media for legacy `EvidenceFile` records. Restore verifies the inventory and refuses to restore into an existing database unless `--replace-existing` is explicit. The command does not coordinate a transactionally consistent snapshot across database and storage; pause writes and the worker during recovery-grade backups.
- Restore media is additive/overwrite-by-key and does not delete objects absent from the backup. Database and media restoration are not atomic together. Off-site backup copying and a real restore drill remain outstanding.

### Documentation
- `README.md`, `docs/deployment.md`, `docs/production-readiness.md` and `docs/runbook.md` updated to reflect the current source and its restrictions.
- `docs/phase3-2-completion.md` records the source changes, constraints and remaining validation/external gates.

## Existing application functionality (from prior source reviews; still needs runtime verification)

- Supporter, shelter, kitchen and administrator portals.
- Shelter/provider verification and food listing management.
- Food safety review and criteria sign-off workflow.
- Orders, payments abstraction, provider fulfilment, shelter receipt and feeding reports.
- Disputes, notification preferences, media moderation, audit history and background jobs.
- Dockerfiles and Compose configuration for database, API, worker and frontend.

## Not yet verified

- Backend tests and migrations against the target PostgreSQL version.
- Frontend type check, production build and browser journeys for all four roles.
- Docker image build/start and runtime API URL routing.
- Concurrency behaviour for criteria sign-off and stock/order operations.
- S3 access policies, upload/download, backup and restore.
- Private evidence permissions and signed-link expiry, including legacy `EvidenceFile` rows backed by the local private-media directory when S3 is active.
- Backup restore into a fresh database and explicit replacement of an existing database.
- Recovery-grade backup consistency during concurrent writes (the operational procedure requires a maintenance window and paused worker).
- Production health, monitoring, alerts and recovery procedures.
- Shared rate-limit storage: current throttles use per-process local memory while Gunicorn starts two workers; use shared cache or a documented single-worker pilot configuration before public exposure.
- Confirm the trusted `X-Forwarded-Proto` header is preserved from the TLS ingress through Next.js rewrites to Django.

## External blockers before real production orders

- Qualified veterinarian/food-safety adviser must review and sign the actual criteria; all real listings need current approvals under that version.
- Provider-specific live payment integration, merchant account and signed webhook implementation.
- Real email delivery provider and verified sending domain.
- S3-compatible bucket, correct public/private policies, hosting, DNS and TLS.
- Indian legal/tax review of privacy, retention, deletion, consumer/ecommerce obligations, fees, taxes and refunds.
- Backup destination in an independent account/region and a completed restore drill.

## Current instruction for this pass

BUILD AND SOURCE REVIEW ONLY. Do not interpret this status file as test or production evidence. Run validation only in a separately authorized verification phase.
