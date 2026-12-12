# SecondBowl production readiness

**Verdict: not production-ready.** Phase 3.2 source corrections are implemented in the current working copy, but no tests, builds, type checks, browser journeys, deployment or restore drill were run in this pass.

## Implemented in source (not runtime-verified)

- Modular Django/DRF backend and Next.js supporter, shelter, kitchen and admin experiences.
- Shelter/provider onboarding and verification.
- Food listings, human suitability review, criteria sign-off and centralized orderability.
- Orders, payment records/webhook interface, fulfilment, shelter receipt and feeding reports.
- Disputes across supporter, shelter, kitchen and staff perspectives.
- In-app notifications, per-category preferences and queued email delivery.
- Public/private media storage and moderation.
- Audit history, background jobs and administrative operations.
- API and frontend Dockerfiles; Compose services for PostgreSQL, API, worker and web.
- Production startup checks for secret placeholder values, PostgreSQL use and credentials, host/origin configuration, HTTPS URLs and S3 bucket configuration.
- Runtime `API_URL` configuration for the Next.js server.
- PostgreSQL client utilities in the API image for backup operations.
- Persistent `/backups` Compose volume.
- `db_backup` command with database/media export, S3 public/private prefix export, manifest checksums and conservative restore safeguards.
- Food demo flag enforced independently from the DEMO_ONLY status.
- Single active food-safety criteria sign-off represented with a conditional unique constraint and atomic replacement/revocation logic.

## Still required before a public pilot

1. Run the full backend test suite and update fixtures that predate Phase 3.
2. Run frontend unit tests, `tsc --noEmit` and `next build`.
3. Execute browser journeys for supporter, shelter, kitchen and admin roles.
4. Exercise API permission boundaries, payment idempotency, webhook signature handling, order stock concurrency and dispute privacy.
5. Verify the production Docker Compose configuration on staging with real PostgreSQL and S3-compatible storage.
6. Perform a complete backup and restore drill, including private and public S3 media.
7. Obtain a qualified human sign-off for the food-safety criteria and validate every live food listing under the active version.
8. Implement and verify a provider-specific live payment gateway adapter. The existing test gateway and generic HMAC webhook do not establish live payment integration.
9. Configure a real email provider and verify delivery, retries, bounce handling and sender-domain configuration.
10. Complete legal/tax review of privacy, consent, retention, deletion, consumer obligations, fees, taxes, refunds and applicable animal/food rules.
11. Complete operational monitoring, error alerts, access controls, incident response and backup retention policies.

## External requirements

- Merchant account and official payment gateway credentials/documentation.
- Email provider account and verified sending domain.
- S3-compatible bucket, region, IAM credentials or workload role, and public/private bucket policies.
- Hosting, DNS and TLS.
- Veterinary/food-safety adviser.
- Indian legal and tax advice appropriate to the final operating model.

## Release rule

Do not equate implementation with verification. Do not accept live orders until food-safety approval, payment processing, private-media access controls, data recovery, security review and all four user journeys have been validated in a production-like staging environment.
