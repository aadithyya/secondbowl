# SecondBowl — Project Status and Remaining Work

_Updated 2026-12-12: design-system integration across all four role experiences._

## 1. What SecondBowl is

SecondBowl is a Kerala-first animal-shelter food-support platform. Supporters select verified shelters and fund suitable everyday food from verified food providers/kitchens. Kitchens accept and fulfil orders. Shelters independently confirm what they receive. Supporters can then see recorded impact and, where available, feeding reports.

The core idea is to make support traceable. A payment, provider dispatch, delivery, shelter receipt and feeding report are separate events. One must never be treated as proof of another.

## 2. What is included in this ZIP

This bundle combines two separate project artifacts:

- The latest available application source snapshot: `secondbowl-phase3-2-complete.zip`, recovered from the user's file library and extracted under `application/paws/`.
- The completed UI/brand package: the normalized UI package, containing the original uploaded UI export, a locally navigable 10-screen prototype, brand reference boards and design documentation, under `design-and-prototype/`.

The two are delivered together for convenience. The standalone HTML prototype has not been merged into or proven equivalent to the Next.js application frontend.

## 3. Work represented in the application source

The source snapshot contains:

### Application structure
- Next.js, React and TypeScript frontend.
- Python, Django and Django REST Framework backend.
- PostgreSQL deployment configuration and SQLite development support.
- A modular-monolith structure; no microservice split is introduced.
- Dockerfiles, Docker Compose, environment example and GitHub CI workflow files.

### Product areas present in source
- Supporter experience: shelter discovery/detail, food discovery, cart, payment/order pages, profile, saved shelters and impact.
- Shelter experience: application/onboarding, requirements, incoming orders, order history and receipt-related workflows.
- Provider/kitchen experience: provider application/profile, listings and fulfilment-related API functions.
- Admin/operations experience: shelter/provider review, food review, order operations, disputes, payments, media moderation, configuration, audit and job visibility.
- Accounts, authorization, notifications/preferences, documents/media, receipts/evidence and order state management.

### Phase 3.2 source corrections recorded in the source snapshot
- Demo food is independently prevented from being treated as real approved food.
- Criteria sign-off now has an explicit active state, with superseded/revoked history and a database constraint intended to prevent multiple active sign-offs.
- Runtime API URL configuration is passed into the Next.js runtime stage.
- Compose dependencies and API health checking were strengthened.
- Backup/restore code was expanded for SQLite/PostgreSQL and local/S3 media, with a manifest and SHA-256 inventory.
- Production configuration checks were strengthened for secrets, hosts, HTTPS, S3 and email settings.

These describe code and source structure. They do not imply that the features have passed runtime testing or are ready for real transactions.

## 4. Design and UI work included

### 4a. Design system integrated into the Next.js app

The SecondBowl design system (from the Stitch UI export) is now implemented in
`application/paws/web/src/styles/sb.css` and applied consistently across all four role experiences:

- Supporter: home, explore, shelter detail, food detail, cart, payment, order tracking, success, impact, profile.
- Shelter portal: incoming orders, order detail with receipt confirmation and feeding updates, history, profile and needs.
- Kitchen (provider) portal: orders with fulfil/decline actions, listings, kitchen profile.
- Admin/operations: overview, orders, disputes, food review, media, shelters, kitchens, payments, users,
  profile changes, integrations, operations, settings and audit.

Shared shells (`Page`, `PortalPage`, `AdminPage`), top bar, bottom navigation, cards, badges, chips,
buttons, form controls and the timeline all come from one token set. The documented contract is in
`design-and-prototype/docs/DESIGN_SYSTEM_IMPLEMENTED.md`.

Accessibility work included: skip link, `:focus-visible` outlines, 44-48px touch targets,
`aria-current`/`aria-pressed`/live regions, and reduced-motion support. Fonts are self-hosted
(Manrope, Montserrat) so nothing renders with a missing font when third-party requests are blocked.

### 4b. Standalone prototype (unchanged)

The design package contains:
- 10 standalone HTML screens: boot, supporter home, shelter discovery, shelter detail, food discovery, order tracking/impact, login, sign-up, partner login and partner sign-up.
- A local launcher at `design-and-prototype/prototype/index.html` and normalized local navigation between the screens.
- An unmodified copy of the original UI export.
- Brand and app-icon reference boards.
- Design-system notes and a UI implementation roadmap.

The UI prototype is separate from the app's Next.js frontend. It uses illustrative hard-coded data and some external assets. Its interactions must not be mistaken for connected APIs, authentication, payments or persisted orders.

## 5. What is not verified

The latest source snapshot's `application/paws/STATUS.md` states that the following were not run during that pass:
- Backend tests and migrations against the target PostgreSQL version.
- Frontend type checking and production build.
- Browser journeys for all four roles.
- Docker image build/start and runtime API URL routing.
- Concurrency checks for criteria sign-off and stock/order operations.
- S3 upload/download, access-policy and backup/restore tests.
- Private evidence permissions and signed-link expiry tests.
- A full database/media restore drill.

### Design-system integration pass (2026-12-12)

During the design-system integration, the following were run and passed in the development workspace:
- `tsc --noEmit` (TypeScript type check) across the Next.js app.
- `next build` (production build) for all 41 routes.

These were run to verify that the redesign compiles; they are not a substitute for the full list above.

What was **not** possible in that environment:
- Visual verification (screenshots). The browser could not be installed in the sandbox, so no
  screenshot-based check was performed; nothing in this bundle claims visual verification.
- Backend tests, Docker startup, and browser journeys for the four roles.
- Installing the updated `package.json` (the unused Plus Jakarta Sans font dependency was removed;
  run `npm install` to refresh the lockfile).

No new application tests, browser tests, Docker startup or restore drills were run during this
documentation pass. The packaging script (`tools/package.sh`) builds and verifies the ZIP with
`unzip -t` when a shell is available.

## 6. What remains before a real pilot

### Product and animal food safety
- Freeze the operational food-category, affordability, dietary and suitability rules.
- Have a qualified veterinarian or relevant food-safety adviser review and sign the actual suitability criteria.
- Require a current human approval for every real food listing. Automated keyword checks may flag risk but cannot grant approval.
- Complete shelter and kitchen verification, suspension, renewal and audit procedures.

### Real commerce and order operations
- Implement and verify an adapter for the selected live payment gateway, including its provider-specific signed webhooks, idempotency, amount/currency validation, failure handling, refunds and reconciliation.
- Confirm checkout uses server-calculated prices and cannot trust browser-supplied totals.
- Complete operational handling for provider acceptance, preparation, dispatch, delivery, shelter receipt, disputes and feeding reports.
- Keep kitchen delivery distinct from shelter receipt confirmation and feeding reports.

### Notifications and service infrastructure
- Configure a real email provider and verified sending domain; test delivery failures, retries and bounce handling.
- Choose and configure production hosting, PostgreSQL, S3-compatible storage, private/public storage policies, DNS and TLS.
- Use shared rate-limit storage or an explicitly constrained deployment, because the source status notes local-memory throttles are not shared between multiple Gunicorn workers.
- Confirm the trusted TLS ingress proxy overwrites `X-Forwarded-Proto` correctly.
- Configure monitoring, alerts, log retention and incident procedures.

### Recovery and governance
- Copy backups to a separate secured account/region and complete an actual restore drill.
- Use a maintenance window and pause writes/worker for recovery-grade snapshots; the source docs note database and media backup are not atomic.
- Complete Indian privacy, retention, deletion, consumer/e-commerce, tax, fee and refund legal review.
- Complete role-by-role security testing and end-to-end acceptance tests.

### Product completion after core launch gates
- Finish and validate all shelter, kitchen and admin workflows against real operational scenarios.
- Confirm whether Kerala launch coverage is a defined district pilot or the full state; do not imply statewide coverage unless it is implemented.
- Implement and review product serving counts, price per serving, weight and price per kg, with admin-configurable affordability thresholds.
- Complete accessible loading, empty, error, rejected, unavailable, cancellation and dispute states.

## 7. Completion estimate

A single percentage is misleading because source code, screens, integrations and production readiness are different things. The source snapshot has a substantial amount of implementation, but its own status says runtime validation was not performed. Therefore this bundle does **not** assign a new overall completion percentage or call the project production-ready.

Practical status:
- **Application source:** substantial implementation present; TypeScript check and production build passed after the design-system integration, other runtime status unverified.
- **Design system:** integrated across supporter, shelter, kitchen and admin experiences.
- **Standalone UI prototype:** 10 screens packaged and locally navigable.
- **Brand/design material:** reference boards and design notes included.
- **External/production integrations:** incomplete or not configured for a real launch.
- **Verification evidence:** type check and build passed; browser, backend-test, Docker and restore evidence not supplied.

## 8. Authoritative project instructions

For further development, use these files inside `application/paws/`:
- `AGENTS.md` — product and engineering constraints.
- `STATUS.md` — precise snapshot status and validation gaps.
- `docs/production-readiness.md` — launch gates.
- `docs/deployment.md` — deployment configuration and operations.
- `docs/security-and-privacy.md` — security/privacy notes.
- `docs/runbook.md` — operational procedures.

Do not treat the included UI-only report under `design-and-prototype/docs/` as the status of the combined source bundle; it documents the UI package in isolation.
