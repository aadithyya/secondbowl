# SecondBowl operational runbook

**These instructions are source-documented and remain UNTESTED on production infrastructure.** Read `STATUS.md`, `docs/deployment.md` and `docs/production-readiness.md` before operating a live environment.

## Local development

```sh
cp .env.example .env
docker compose up --build
docker compose exec api python manage.py seed_demo
```

Seeded users, shelters, kitchens and food are demonstration data only. They are not real partners or real food approvals.

## Production environment

Set `DJANGO_ENV=production`, `DJANGO_DEBUG=0`, a cryptographically generated secret, a strong PostgreSQL password, real `ALLOWED_HOSTS`, HTTPS `CSRF_TRUSTED_ORIGINS`, HTTPS `SITE_URL`, and complete S3 configuration. Production refuses SQLite, local media, known placeholder/short secrets, default/short PostgreSQL passwords and incomplete public media configuration. See `docs/deployment.md` for the full environment contract.

The test payment flow is fake and must not be used in production. A provider-specific live adapter and webhook mapping must be implemented and verified from the selected gateway's official documentation. SMTP/email is optional until a real provider and sender domain are configured. When email is enabled in production, set `NOTIFY_EMAIL=1`, `EMAIL_PROVIDER=smtp` and all SMTP credentials plus a verified `DEFAULT_FROM_EMAIL`.

## Background worker

Compose runs `python manage.py run_jobs --loop --interval 15` in the worker service. The worker waits for the API healthcheck and receives the same production-required host/origin/site configuration as the API. Use the Admin → Operations page and container logs to inspect overdue or failed jobs. Do not rely on the frontend status alone for incident investigation.

## Backups

The project does not implement a global read-only maintenance lock or a transactionally consistent snapshot across PostgreSQL and object storage. For a recovery-grade backup, schedule a maintenance window, stop all application writers and the worker, and leave PostgreSQL and the object store available. Stop `web`, `worker` and `api`, then run the backup in a one-off API container:

```sh
docker compose stop web worker api
docker compose run --rm --no-deps api python manage.py db_backup --dir /backups
docker compose up -d --wait api
docker compose up -d worker web
```

Do not proceed while external scripts or other application instances can still write to the database or bucket. The command records a SHA-256 inventory in `backup-manifest.json`. PostgreSQL backups use custom format and require the PostgreSQL 16 client tools in the API image. For local media, both `public_media/` and `private_media/` are copied. For S3, the current objects under `public/` and `private/` are downloaded, and residual local media trees are also copied for older evidence/document records. S3 object-version history is not exported.

Copy completed snapshots to an encrypted, access-restricted destination in an independent account or region. The Docker `/backups` volume survives container recreation but is not an off-site disaster-recovery copy.

## Restore

Restore with public traffic and the worker stopped, leaving PostgreSQL and object storage available. Use the same database and media backend as the backup:

```sh
docker compose stop web worker api
docker compose run --rm --no-deps api python manage.py db_backup --restore /backups/<snapshot-directory>
docker compose up -d --wait api
docker compose up -d worker web
```

The command verifies the manifest and checksums before changing data. It refuses an existing non-empty database unless `--replace-existing` is explicitly supplied. For PostgreSQL, that option uses `pg_restore --clean --if-exists` on objects represented in the archive and is destructive to matching objects; restoring to a fresh database is preferred. Media restore is additive/overwrite-by-key and does not delete objects absent from the backup. Database and media restore are not atomic together. Keep a separate pre-restore backup, verify references and application behaviour before reopening traffic, and plan orphan cleanup separately.

## Food safety

Only a qualified human adviser can review and sign the platform criteria. A superuser records the external sign-off, but entering a name and qualification in the application does not itself establish that the adviser actually approved the criteria. No real food should be orderable until the external sign-off exists and each real listing has a current, non-provisional approval under the active criteria version. Demo listings must remain `is_demo=True` and `DEMO_ONLY`; they cannot be approved as real food.

## Payments and refunds

The current test gateway is a fake development path. The generic webhook verifier uses HMAC-SHA256 over the request body and is not a substitute for a provider-specific live adapter. A real adapter must implement the selected provider's documented signature verification, event mapping, idempotency and refund operations. Do not mark manual refunds complete without recording the actual external refund/transfer reference.

## Deployment incidents

- API healthcheck failure: inspect API logs, database reachability, migrations and environment configuration.
- Worker overdue: inspect worker container state and job logs; confirm it has all production-required settings and can reach the database and email provider.
- S3 failure: inspect bucket, region, workload identity/credentials, endpoint, CORS/CDN/public prefix and private prefix policy.
- Private evidence exposure: disable public access to the relevant bucket/prefix immediately, rotate affected credentials/URLs as appropriate, preserve audit records and follow the incident-response process.
