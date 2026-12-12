# SecondBowl deployment guide

**This guide describes the deployment configuration in the repository. It is not evidence that a production deployment has been run. Read `STATUS.md` and `docs/production-readiness.md` first. Do not accept public orders until the verification and external approval gates are complete.**

## Services

- `db`: PostgreSQL 16 with its data in the `pgdata` volume.
- `api`: Django + Gunicorn. It applies migrations before starting and exposes `/api/v1/health/` for health checks.
- `worker`: the same API image running `python manage.py run_jobs --loop`. It starts after the API is healthy.
- `web`: Next.js. Its server-side `API_URL` points to the internal API service; browser calls use the Next.js proxy.

The API image contains PostgreSQL 16 client tools (`pg_dump`, `pg_restore`, `psql`) for the database backup command. The backup directory is mounted as a separate persistent Docker volume at `/backups`.

## Local development

```sh
cp .env.example .env
docker compose up --build
docker compose exec api python manage.py seed_demo
```

Open `http://127.0.0.1:3000`. Seeded users and data are sample data only. The example credentials and database password are for local development and must not be reused in production.

Without Docker, run the API and frontend separately using the instructions in `README.md`. Local development may use SQLite and local media.

## Production configuration

Use a deployment secret manager or a protected environment file. Do not commit production credentials.

Required settings include:

- `DJANGO_ENV=production`.
- A randomly generated `DJANGO_SECRET_KEY` of at least 50 characters. Obvious example/placeholder values are rejected at startup; the application checks length and known placeholders, not entropy, so generate it with a cryptographically secure secret generator and store it in a secret manager.
- `DJANGO_DEBUG=0`.
- A PostgreSQL `DATABASE_URL` with a non-default password of at least 20 characters. URL-encode reserved characters in the URL. `POSTGRES_PASSWORD` must match the password in `DATABASE_URL`. If `DATABASE_URL` is left blank in `.env`, Compose constructs it from `POSTGRES_*`; in that case use a URL-safe password, or provide an explicitly URL-encoded `DATABASE_URL` for passwords containing reserved URL characters.
- Explicit `ALLOWED_HOSTS` containing the public production hostnames and the internal `api` service hostname where requests are proxied directly to Django (no wildcard and no localhost-only list). The application adds `127.0.0.1` and `localhost` for the in-container healthcheck; these do not replace the required public hostnames.
- `CSRF_TRUSTED_ORIGINS` containing HTTPS origins and `SITE_URL` set to the public HTTPS application URL.
- `STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_REGION` (or `AWS_DEFAULT_REGION`, which Compose also passes through) and `S3_PUBLIC_BASE_URL` using HTTPS. Set both `S3_ACCESS_KEY_ID` and `S3_SECRET_ACCESS_KEY`, or leave both empty when the runtime identity uses an instance/task role. `S3_ENDPOINT_URL` is optional for AWS and should point to the approved HTTPS S3-compatible endpoint when using another provider; production rejects an HTTP endpoint.
- The bucket's `private/` prefix must not be readable through the public base URL or public bucket policy. Only the `public/` prefix is intended for public images.
- Postgres, media and backup storage must use separate access controls. The `/backups` Docker volume is persistent relative to container recreation, but it is not an independent off-site backup. Copy completed backups to a separately secured destination and test restoring them.

The application refuses to start in production with local-disk media storage, incomplete S3 settings, a short or known-placeholder Django secret, a default/short PostgreSQL password, missing production hosts/origins, or an HTTP `SITE_URL`, S3 endpoint or public media URL.

### Payment and email gates

`PAYMENT_GATEWAY=test` is a development-only fake payment flow. It does not charge real money. The generic signed webhook is not itself a provider-specific live gateway adapter. Before production checkout, implement and verify an adapter against the selected gateway's official documentation, including its signature scheme, event mapping, idempotency, amount/currency checks, settlement and refund workflow. Do not merely change the environment variable and assume payments are live.

Email remains optional until a real provider is configured. For production SMTP set `NOTIFY_EMAIL=1`, `EMAIL_PROVIDER=smtp`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL` to a sender address on a domain verified with the provider. When email is enabled in production, startup rejects the console backend, missing SMTP credentials or the example `.invalid` sender. Verify bounce and retry handling with the provider.

### HTTPS and networking

Terminate TLS in front of the `web` service. Keep the Django API and PostgreSQL services private; do not publish their ports directly to the internet. Set `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and `SITE_URL` to the actual public domains. The API uses secure cookies, HTTPS redirect and HSTS when `DJANGO_ENV=production`. Because Django trusts `X-Forwarded-Proto` to identify HTTPS behind the TLS terminator, the trusted ingress proxy must overwrite that header with the actual connection scheme; it must not pass through a client-supplied value. Ensure the Next.js `/api` rewrite preserves this trusted header when forwarding the HTTPS browser request to Django; confirm that in the later runtime verification phase. The container healthcheck sends the trusted header internally so the HTTP loopback probe is not redirected to a TLS endpoint that does not exist inside the API container.

The current REST throttles use Django's default local-memory cache, while the API image starts two Gunicorn worker processes. That means throttle counters are not shared across workers. Before a public pilot, either configure a shared cache backend for rate limits or use an explicitly documented single-worker deployment until shared throttling is in place.

## Database migrations

The API container runs `python manage.py migrate --noinput` before Gunicorn starts. Review every migration in a staging environment and take a database backup before deploying schema changes. A deployment should be rolled back by a documented database restore procedure, not by deleting migration records.

## Background worker

The worker runs the existing Django job runner. It receives the same production host, CSRF-origin, site URL, database and storage settings required to import Django settings. The Compose service waits for the API healthcheck, which confirms that the API process has started and the database is reachable. The admin Operations page reports overdue jobs; confirm the worker is running and that job errors are visible in logs.

## Backup and restore

The command backs up the configured database and media backend. It writes a versioned `backup-manifest.json` containing a SHA-256 inventory. A restore refuses incomplete backups and verifies the inventory before modifying data.

For a recovery-grade backup, pause application writes first. The repository does not implement a global read-only maintenance lock, so stop the frontend, API and worker while leaving PostgreSQL running. The one-off API container can then run the command against the same database and mounted backup volume:

```sh
docker compose stop web worker api
docker compose run --rm --no-deps api python manage.py db_backup --dir /backups
docker compose up -d --wait api
docker compose up -d worker web
```

Do not run this procedure while external scripts or other application instances can still write to the database or bucket.

For PostgreSQL, the command writes a custom-format `db.dump`. The API image contains PostgreSQL 16 client utilities, matching the Compose database major version. For SQLite development it writes `db.sqlite3`.

For local media storage, the snapshot contains `public_media/` and `private_media/`. For S3 storage, it downloads the current objects under the `public/` and `private/` prefixes into `s3_objects/` and records their content type and cache-control metadata. It also copies any remaining local `public_media/` and `private_media/` trees. This is required for historical `EvidenceFile` records from older releases, which refer directly to local private files even after the main MediaAsset storage backend has moved to S3. S3 object version history is not exported; the backup captures the current object at each key.

Restore with public traffic and the worker stopped, using the same database and media backend as the backup. Leave PostgreSQL running and use a one-off API container:

```sh
docker compose stop web worker api
docker compose run --rm --no-deps api python manage.py db_backup --restore /backups/<snapshot-directory>
docker compose up -d --wait api
docker compose up -d worker web
```

If the target database already contains tables or a non-empty SQLite file, the command refuses by default. After taking a separate pre-restore backup and confirming the target, an operator can explicitly allow replacement of objects represented in the backup:

```sh
docker compose stop web worker api
docker compose run --rm --no-deps api python manage.py db_backup --restore /backups/<snapshot-directory> --replace-existing
docker compose up -d --wait api
docker compose up -d worker web
```

For PostgreSQL, `--replace-existing` uses `pg_restore --clean --if-exists` for objects contained in the archive. Restoring into a newly created database is preferred for a complete recovery because unrelated objects not present in the archive are not automatically removed. The restore operation is destructive to matching existing objects.

Media restore is additive/overwrite-by-key: it restores S3 keys and copies local media files present in the backup; it does not delete objects absent from the backup. This avoids accidental deletion but can leave orphaned objects. A recovery runbook must address orphan cleanup separately after the database has been restored and references reconciled.

The database and media restore are not one atomic transaction. The backup command also does not lock application writes while it takes the database and media snapshots, so a backup taken during concurrent uploads, moderation or deletion may capture adjacent rather than identical points in time. For a consistent recovery point, schedule a maintenance window, pause supporter/provider/shelter writes and the background worker, take the backup, then resume traffic. Restore media first, then the database; retain a separate pre-restore copy and verify the application before reopening traffic. Backups contain private evidence and personal data: restrict access and encrypt the backup destination. Copy completed snapshots to an independent account/region or backup service; a Docker named volume alone is not disaster recovery.

## Food-safety sign-off

The food-safety criteria endpoint is superuser-only. A veterinarian or appropriately qualified food-safety adviser must review and sign the actual criteria; an administrator entering a name in the interface is not a substitute for obtaining that professional approval. Until a valid criteria sign-off exists and each real listing has a current human approval under that version, no real food is orderable.

Demo food is separate from real food. Its `is_demo` flag and `DEMO_ONLY` status must agree. It must never be approved as real food. Demo orders are development-only and disabled in production.
