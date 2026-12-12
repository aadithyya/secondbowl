# Security and privacy: what exists and what is tested
Each line names the test file that proves it (all under `api/tests/`).
- Backend role checks for supporter, shelter member, provider member, operations, admin; users see only their own orders (`test_supporter_journey`, `test_onboarding_and_admin`).
- Anonymous requests to every private endpoint get 403; session POSTs without a CSRF token are refused (`test_hardening`).
- Passwords validated by Django's four standard rules; login/register limited to 10 per minute per client, orders 60 per hour, uploads 30 per hour (`test_onboarding_and_admin`, `test_hardening`).
- Shelter address and phone never appear publicly or to supporters; a provider sees them only after accepting a direct-delivery order (`test_fulfilment_and_evidence`).
- Uploads: type checked by content, 5 MB cap, max 5 photos, photos rebuilt from pixels so EXIF/GPS is dropped, stored outside any public path, served through signed links that expire in 10 minutes (`test_fulfilment_and_evidence`). Verification documents are admin-only and need both a signed token and an admin session (`test_onboarding_and_admin`).
- Money: integer paise, price snapshot on every order line, duplicate orders blocked by idempotency key, no overselling, webhook signature and exact-amount checks, replayed callbacks change nothing (`test_supporter_journey`, `test_hardening`).
- Audit: order events, food reviews, verification decisions, receipts, and the audit log cannot be edited or deleted through the application (`AppendOnlyModel`). A database administrator can still change rows; DB-level protection is not set up.
- Static and dependency checks run clean today: bandit (medium and above), pip-audit, `check --deploy` with production settings. CI runs them plus gitleaks, but CI itself has not run on GitHub yet.

## Known gaps
No notifications, no refunds or disputes, throttling is per process, no shared cache, no malware scan on uploads (PDFs are served as downloads only), no data-retention or deletion policy, no DB-level audit protection, privacy notice and consent screens not written. Indian legal requirements (DPDP Act, consumer protection, payment rules, FSSAI, animal-welfare and local feeding rules) have not been researched or reviewed by a professional.
