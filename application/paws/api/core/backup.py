"""SQLite logical backup/restore (dev and tiny pilots only). Postgres uses pg_dump: see docs/runbook.md."""
import sqlite3, tarfile
from django.conf import settings
from django.db import connection
def backup_sqlite(dest_sql):
    connection.ensure_connection()
    with open(dest_sql, "w", encoding="utf-8") as f:
        for line in connection.connection.iterdump(): f.write(line + "\n")
def restore_sqlite(sql_file, dest_db):
    db = sqlite3.connect(dest_db); db.executescript(open(sql_file, encoding="utf-8").read()); db.commit(); return db
def backup_evidence(dest_tar):
    with tarfile.open(dest_tar, "w:gz") as t:
        if settings.PRIVATE_MEDIA_ROOT.exists(): t.add(settings.PRIVATE_MEDIA_ROOT, arcname="private_media")
