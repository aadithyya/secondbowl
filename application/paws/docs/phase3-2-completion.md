# SecondBowl Phase 3.2 — implementation report

**Status: source changes written; not validated at runtime.** No tests, builds, type checks, browser automation, benchmarks, Docker startup or backup/restore drills were run in this pass.

## Implemented in this pass

### Food eligibility and sign-off

- `FoodListing.is_demo` is an independent guard in `orderability()`.
- Demo records must remain `DEMO_ONLY`; they cannot pass ordinary human approval.
- Real food eligibility requires `is_demo=False` and a current non-provisional approval under the active criteria version.
- The public eligible-listing query mirrors the real/demo constraints.
- Public food JSON uses the model's `is_demo` flag for its demo label.
- Food-review service refuses a review decision on demo food.
- Criteria sign-off has an explicit active flag, a database conditional unique constraint and a migration that marks only the latest unrevoked historical sign-off active.
- Replacing and revoking a sign-off is transactional; no fallback to superseded criteria exists.

### Runtime and deployment configuration

- Next.js `API_URL` is passed to the production runtime and to the build-time rewrite configuration.
- The API healthcheck probes the existing database-aware health endpoint and sends the trusted forwarded-protocol header required when production HTTPS redirect is enabled.
- Loopback hostnames are added for the in-container healthcheck, while production still requires at least one real public hostname in `ALLOWED_HOSTS`.
- The worker receives the same production-required host, CSRF-origin, site, S3-region and email settings as the API.
- Production validates S3 bucket, public URL, region, credential-pair and HTTPS endpoint configuration.
- Production rejects known placeholder/short Django secrets and default/short PostgreSQL passwords. Secret randomness must still be generated securely outside the application.
- If email is enabled in production, only configured SMTP is accepted; host credentials and a non-placeholder sender address are required.
- Verification-document storage keys are prevented from being written or read through the public storage path. The main S3 client accepts `S3_REGION` or `AWS_DEFAULT_REGION`, matching the backup client.

### Backup and recovery

- The backup command handles SQLite and PostgreSQL, records a SHA-256 file inventory and verifies the snapshot before restore.
- PostgreSQL client utilities are installed in the API image.
- S3 backups include current `public/` and `private/` objects plus metadata.
- S3-mode backups also copy residual local media trees for legacy `EvidenceFile` and document records that still point to local private-media files.
- Restore copies both S3 objects and residual local media when S3 is configured.
- Existing databases are not overwritten unless `--replace-existing` is explicitly supplied.
- Restore remains additive for media and does not delete objects absent from the snapshot.
- The repository has no global write lock. Documentation now requires stopping web/API/worker writers while keeping the database available, using a one-off API container for a recovery-grade backup or restore.
- Backups are not a single atomic database-plus-object-store snapshot. S3 version history is not exported; off-site copies and restore drills remain external operational requirements.

### Documentation and repository hygiene

- Deployment and operational runbooks describe the maintenance-window backup/restore procedure, HTTPS proxy-header requirement, S3 configuration, email configuration and legacy local evidence handling.
- Backup directories and dump files are ignored by Git.

## Main files changed

- `api/food/models.py`
- `api/food/migrations/0009_criteria_signoff_active.py`
- `api/platform_admin/operations_views.py`
- `api/shelters/views.py`
- `api/config/settings.py`
- `api/assets/storage.py`
- `api/core/management/commands/db_backup.py`
- `api/Dockerfile`
- `web/Dockerfile`
- `docker-compose.yml`
- `.env.example`
- `.gitignore`
- `docs/deployment.md`
- `docs/runbook.md`
- `STATUS.md`

## Still outstanding

1. Run the backend tests and repair old fixtures/migrations where needed.
2. Run frontend TypeScript checks, production build and four-role browser journeys.
3. Start the complete Compose stack in a staging environment and verify the API healthcheck, worker, frontend runtime API URL and database migrations.
4. Exercise real S3 public/private permissions, uploads, signed access, S3 backup and restore, and legacy local evidence restoration.
5. Complete a fresh-database restore and a separately authorized existing-database replacement drill.
6. Add independent off-site backup storage, encryption and restore monitoring.
7. Implement and verify a provider-specific live payment gateway adapter, webhook idempotency, settlement and refunds.
8. Configure and verify a real email provider and sender domain.
9. Obtain documented approval of food-safety criteria from a qualified veterinarian or adviser and review each live food listing against the active criteria.
10. Complete Indian legal/tax review of privacy, retention, account deletion, consumer/ecommerce obligations, fees, taxes and refunds.
11. Configure production hosting, DNS, TLS, secrets, logging, monitoring, alerting and incident response.
12. Configure shared rate-limit storage or document a single-worker pilot; current local-memory throttles are process-local while Gunicorn starts two workers.
13. Verify the trusted `X-Forwarded-Proto` header is preserved through the ingress → Next.js rewrite → Django request path.

## Readiness statement

This pass closes several source-level correctness and deployment-configuration gaps. It does not establish that the application works in a running environment. SecondBowl remains **not production-ready** until the verification phase and external approval/configuration gates are completed.
