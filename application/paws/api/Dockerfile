# SecondBowl API image. Build from the repository root:
#   docker build -f api/Dockerfile -t secondbowl-api ./api
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_DEBUG=0 MEDIA_ROOT_DIR=/data BACKUP_ROOT_DIR=/backups

# Keep pg_dump/pg_restore/psql aligned with the PostgreSQL 16 service image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl gnupg \
    && install -d /usr/share/postgresql-common/pgdg \
    && curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | gpg --dearmor -o /usr/share/keyrings/postgresql.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/postgresql.gpg] https://apt.postgresql.org/pub/repos/apt $(. /etc/os-release && echo "$VERSION_CODENAME")-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client-16 \
    && apt-get purge -y --auto-remove curl gnupg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Persistent volumes are mounted here in Compose. The backup volume is separate
# from the database and media volumes; production operators must still copy it
# to an independent off-site destination.
RUN mkdir -p /data/public_media /data/private_media /backups \
    && useradd --create-home appuser \
    && chown -R appuser /data /backups /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=5s --start-period=40s --retries=5 \
    CMD python -c "from urllib.request import Request, urlopen; req = Request('http://127.0.0.1:8000/api/v1/health/', headers={'X-Forwarded-Proto': 'https'}); urlopen(req, timeout=3).read()" || exit 1

# Migrations run before the application server starts. The Compose worker waits
# for this service's healthcheck, which also confirms the database is reachable.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --access-logfile -"]
