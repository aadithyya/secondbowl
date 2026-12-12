"""Back up and restore the database plus public/private media.

The command records an integrity inventory in backup-manifest.json. Local media
is copied from the configured media roots. For S3 storage, the current objects
under the application's public/ and private/ prefixes are downloaded into the
backup, and any residual local media trees are copied for legacy evidence rows.
Restore is deliberately conservative: an existing database requires
--replace-existing. Media restore is additive/overwrite-by-key and never deletes
objects that are not present in the backup.
"""
import hashlib
import json
import mimetypes
import os
import shutil
import sqlite3
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

MANIFEST = "backup-manifest.json"


class Command(BaseCommand):
    help = "Back up or restore the database and both public/private media stores."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=os.environ.get("BACKUP_ROOT_DIR", "backups"),
                            help="backup root directory (default: BACKUP_ROOT_DIR or ./backups)")
        parser.add_argument("--restore", help="restore from a specific backup directory")
        parser.add_argument("--replace-existing", action="store_true",
                            help="explicitly allow restoring over an existing database")

    def handle(self, *args, **options):
        if options["restore"]:
            if options["replace_existing"]:
                self.stdout.write(self.style.WARNING("Existing database replacement explicitly enabled."))
            self._restore(Path(options["restore"]).expanduser(), options["replace_existing"])
            return
        if options["replace_existing"]:
            raise CommandError("--replace-existing is only valid with --restore")
        self._backup(Path(options["dir"]).expanduser())

    @staticmethod
    def _database_kind():
        engine = settings.DATABASES["default"]["ENGINE"]
        if engine.endswith("sqlite3"):
            return "sqlite"
        if engine == "django.db.backends.postgresql":
            return "postgresql"
        raise CommandError(f"Unsupported database engine for backup: {engine}")

    @staticmethod
    def _pg_env():
        db = settings.DATABASES["default"]
        env = dict(os.environ)
        env["PGPASSWORD"] = db.get("PASSWORD") or ""
        options = db.get("OPTIONS") or {}
        if options.get("sslmode"):
            env["PGSSLMODE"] = str(options["sslmode"])
        return env

    @staticmethod
    def _pg_connection_args():
        db = settings.DATABASES["default"]
        return ["--host", str(db.get("HOST") or "localhost"),
                "--port", str(db.get("PORT") or 5432),
                "--username", str(db.get("USER") or "postgres")]

    def _backup_database(self, destination, kind):
        if kind == "sqlite":
            connection.ensure_connection()
            target = sqlite3.connect(destination)
            try:
                connection.connection.backup(target)
                target.commit()
            finally:
                target.close()
            return

        db = settings.DATABASES["default"]
        cmd = ["pg_dump", "--format=custom", "--no-owner", "--no-privileges",
               *self._pg_connection_args(), "--file", str(destination), str(db["NAME"])]
        result = subprocess.run(cmd, env=self._pg_env(), capture_output=True, text=True)
        if result.returncode:
            raise CommandError(f"pg_dump failed: {(result.stderr or result.stdout).strip()}")

    def _s3_client(self):
        try:
            import boto3
        except ImportError as exc:
            raise CommandError("boto3 is required for S3 media backup") from exc
        return boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL or None,
            region_name=settings.S3_REGION or os.environ.get("AWS_DEFAULT_REGION") or None,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY or None,
        )

    @staticmethod
    def _safe_s3_relative_key(key):
        parts = PurePosixPath(key).parts
        if not parts or parts[0] not in {"public", "private"} or any(p in {"", ".", ".."} for p in parts):
            raise CommandError(f"Refusing to back up unexpected S3 key: {key!r}")
        return Path(*parts)

    def _backup_local_media(self, destination):
        """Copy local media trees, including legacy private evidence left by older releases.

        S3 is authoritative for current MediaAsset objects when STORAGE_BACKEND=s3,
        but older EvidenceFile rows still refer to files under PRIVATE_MEDIA_ROOT.
        Keep both trees in the snapshot so a backend switch does not make those
        historical receipt/feeding-report attachments unrecoverable.
        """
        count = 0
        for name, source in (("public_media", settings.PUBLIC_MEDIA_ROOT), ("private_media", settings.PRIVATE_MEDIA_ROOT)):
            source = Path(source)
            if source.exists():
                shutil.copytree(source, destination / name, dirs_exist_ok=True)
                count += sum(1 for item in (destination / name).rglob("*") if item.is_file())
        return count

    def _backup_s3_media(self, destination):
        client = self._s3_client()
        (destination / "s3_objects").mkdir(parents=True, exist_ok=True)
        metadata = {}
        paginator = client.get_paginator("list_objects_v2")
        for prefix in ("public/", "private/"):
            for page in paginator.paginate(Bucket=settings.S3_BUCKET, Prefix=prefix):
                for item in page.get("Contents", []):
                    key = item["Key"]
                    relative = self._safe_s3_relative_key(key)
                    local = destination / "s3_objects" / relative
                    local.parent.mkdir(parents=True, exist_ok=True)
                    obj = client.get_object(Bucket=settings.S3_BUCKET, Key=key)
                    with local.open("wb") as stream:
                        body = obj["Body"]
                        for chunk in iter(lambda: body.read(1024 * 1024), b""):
                            stream.write(chunk)
                    metadata[key] = {
                        "content_type": obj.get("ContentType") or mimetypes.guess_type(key)[0] or "application/octet-stream",
                        "cache_control": obj.get("CacheControl") or ("public, max-age=31536000, immutable" if prefix == "public/" else "private, no-store"),
                    }
        (destination / "s3-object-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return len(metadata)

    @staticmethod
    def _inventory(root):
        rows = []
        for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name not in {MANIFEST, ".incomplete"}):
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            rows.append({"path": path.relative_to(root).as_posix(), "size": path.stat().st_size, "sha256": digest.hexdigest()})
        return rows

    def _backup(self, backup_root):
        backup_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        destination = backup_root / f"secondbowl-{stamp}-{uuid.uuid4().hex[:6]}"
        destination.mkdir(mode=0o700)
        marker = destination / ".incomplete"
        marker.write_text("Backup in progress; do not restore this directory.\n", encoding="utf-8")

        try:
            db_kind = self._database_kind()
            db_file = destination / ("db.sqlite3" if db_kind == "sqlite" else "db.dump")
            self._backup_database(db_file, db_kind)

            media_backend = settings.STORAGE_BACKEND
            if media_backend == "s3":
                s3_object_count = self._backup_s3_media(destination)
                # Legacy EvidenceFile records still use PRIVATE_MEDIA_ROOT. Keep
                # residual local media in S3-mode backups as well as bucket data.
                local_media_file_count = self._backup_local_media(destination)
            elif media_backend == "local":
                s3_object_count = 0
                local_media_file_count = self._backup_local_media(destination)
            else:
                raise CommandError(f"Unsupported STORAGE_BACKEND: {media_backend}")
            media_objects = s3_object_count + local_media_file_count

            manifest = {
                "format_version": 1,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "database_backend": db_kind,
                "database_file": db_file.name,
                "media_backend": media_backend,
                "media_object_count": media_objects,
                "s3_object_count": s3_object_count,
                "local_media_file_count": local_media_file_count,
                "files": self._inventory(destination),
                "complete": True,
            }
            (destination / MANIFEST).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            marker.unlink(missing_ok=True)
        except Exception:
            # Leave the marker and partial folder in place for diagnosis. Restore
            # refuses any folder that still contains this marker.
            raise

        self.stdout.write(self.style.SUCCESS(f"Backup written: {destination}"))
        self.stdout.write(f"Database: {db_kind}; media backend: {media_backend}; media objects/files: {media_objects}")

    def _verify_backup(self, root):
        manifest_path = root / MANIFEST
        if (root / ".incomplete").exists():
            raise CommandError("This backup is marked incomplete and cannot be restored")
        if not manifest_path.is_file():
            raise CommandError(f"Missing {MANIFEST}; this is not a supported SecondBowl backup")
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Cannot read backup manifest: {exc}") from exc
        if manifest.get("format_version") != 1 or manifest.get("complete") is not True:
            raise CommandError("Unsupported or incomplete backup format")
        root_resolved = root.resolve()
        expected_db_file = "db.sqlite3" if manifest.get("database_backend") == "sqlite" else "db.dump" if manifest.get("database_backend") == "postgresql" else None
        if not expected_db_file or manifest.get("database_file") != expected_db_file:
            raise CommandError("Backup manifest has an unsupported database backend or filename")
        listed_paths = {str(entry.get("path", "")) for entry in manifest.get("files", [])}
        if expected_db_file not in listed_paths:
            raise CommandError("Backup manifest does not include its database backup")
        for entry in manifest.get("files", []):
            relative = PurePosixPath(str(entry.get("path", "")))
            if relative.is_absolute() or not relative.parts or any(p in {"", ".", ".."} for p in relative.parts):
                raise CommandError("Backup manifest contains an unsafe file path")
            path = (root / Path(*relative.parts)).resolve()
            if root_resolved not in path.parents or not path.is_file():
                raise CommandError(f"Backup file is missing or outside the backup directory: {entry.get('path')}")
            if path.stat().st_size != entry.get("size"):
                raise CommandError(f"Backup file size mismatch: {entry['path']}")
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != entry.get("sha256"):
                raise CommandError(f"Backup checksum mismatch: {entry['path']}")
        return manifest

    def _postgres_table_count(self):
        db = settings.DATABASES["default"]
        sql = "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','S','f') AND c.relname NOT LIKE 'pg_%'"
        cmd = ["psql", "-X", "-qAt", *self._pg_connection_args(), "--dbname", str(db["NAME"]), "-c", sql]
        result = subprocess.run(cmd, env=self._pg_env(), capture_output=True, text=True)
        if result.returncode:
            raise CommandError(f"Could not inspect PostgreSQL restore target: {(result.stderr or result.stdout).strip()}")
        try:
            return int(result.stdout.strip() or "0")
        except ValueError as exc:
            raise CommandError("Could not determine whether the PostgreSQL restore target is empty") from exc

    def _restore_postgres(self, dump_file, replace_existing):
        db = settings.DATABASES["default"]
        if not dump_file.is_file():
            raise CommandError("Backup is missing db.dump")
        listing = subprocess.run(["pg_restore", "--list", str(dump_file)], capture_output=True, text=True)
        if listing.returncode:
            raise CommandError(f"Backup is not a valid PostgreSQL archive: {listing.stderr.strip()}")
        table_count = self._postgres_table_count()
        if table_count and not replace_existing:
            raise CommandError("Target PostgreSQL database is not empty. Restore into a fresh database, or repeat with --replace-existing after taking a separate backup.")
        cmd = ["pg_restore", "--no-owner", "--no-privileges", "--exit-on-error"]
        if replace_existing:
            cmd += ["--clean", "--if-exists"]
        cmd += [*self._pg_connection_args(), "--dbname", str(db["NAME"]), str(dump_file)]
        result = subprocess.run(cmd, env=self._pg_env(), capture_output=True, text=True)
        if result.returncode:
            raise CommandError(f"pg_restore failed: {(result.stderr or result.stdout).strip()}")

    def _restore_sqlite(self, backup_file, replace_existing):
        if not backup_file.is_file():
            raise CommandError("Backup is missing db.sqlite3")
        db_path = Path(settings.DATABASES["default"]["NAME"])
        if db_path.exists() and db_path.stat().st_size > 0 and not replace_existing:
            raise CommandError("Target SQLite database already exists. Restore into a fresh path, or repeat with --replace-existing after taking a separate backup.")
        connection.close()
        source = sqlite3.connect(f"file:{backup_file.resolve()}?mode=ro", uri=True)
        target = sqlite3.connect(db_path)
        try:
            source.backup(target)
            target.commit()
        finally:
            target.close()
            source.close()

    def _restore_s3_media(self, root):
        object_root = root / "s3_objects"
        metadata_file = root / "s3-object-metadata.json"
        if not object_root.is_dir() or not metadata_file.is_file():
            raise CommandError("S3 media backup is missing s3_objects/ or s3-object-metadata.json")
        try:
            metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Cannot read S3 object metadata: {exc}") from exc
        client = self._s3_client()
        count = 0
        for path in sorted(p for p in object_root.rglob("*") if p.is_file()):
            key = path.relative_to(object_root).as_posix()
            self._safe_s3_relative_key(key)
            public = key.startswith("public/")
            meta = metadata.get(key, {})
            args = {"Bucket": settings.S3_BUCKET, "Key": key, "Body": path.read_bytes(),
                    "ContentType": meta.get("content_type") or mimetypes.guess_type(key)[0] or "application/octet-stream",
                    "CacheControl": meta.get("cache_control") or ("public, max-age=31536000, immutable" if public else "private, no-store")}
            client.put_object(**args)
            count += 1
        return count

    def _restore_local_media(self, root):
        count = 0
        for name, dest in (("public_media", Path(settings.PUBLIC_MEDIA_ROOT)), ("private_media", Path(settings.PRIVATE_MEDIA_ROOT))):
            source = root / name
            if source.exists():
                shutil.copytree(source, dest, dirs_exist_ok=True)
                count += sum(1 for item in source.rglob("*") if item.is_file())
        return count

    def _restore(self, root, replace_existing):
        root = root.resolve()
        if not root.is_dir():
            raise CommandError(f"Backup directory does not exist: {root}")
        manifest = self._verify_backup(root)
        current_db = self._database_kind()
        if manifest.get("database_backend") != current_db:
            raise CommandError(f"Backup database backend is {manifest.get('database_backend')}; current backend is {current_db}. Cross-backend restore is not supported by this command.")
        if manifest.get("media_backend") != settings.STORAGE_BACKEND:
            raise CommandError(f"Backup media backend is {manifest.get('media_backend')}; current STORAGE_BACKEND is {settings.STORAGE_BACKEND}. Configure the same backend before restoring.")

        database_file = root / manifest["database_file"]
        # Preflight the database target before changing media. This avoids a
        # restore that mutates S3/local files and only then refuses a populated DB.
        if current_db == "sqlite":
            if not database_file.is_file():
                raise CommandError("Backup is missing db.sqlite3")
            db_path = Path(settings.DATABASES["default"]["NAME"])
            if db_path.exists() and db_path.stat().st_size > 0 and not replace_existing:
                raise CommandError("Target SQLite database already exists. Restore into a fresh path, or repeat with --replace-existing after taking a separate backup.")
        else:
            if not database_file.is_file():
                raise CommandError("Backup is missing db.dump")
            listing = subprocess.run(["pg_restore", "--list", str(database_file)], capture_output=True, text=True)
            if listing.returncode:
                raise CommandError(f"Backup is not a valid PostgreSQL archive: {listing.stderr.strip()}")
            table_count = self._postgres_table_count()
            if table_count and not replace_existing:
                raise CommandError("Target PostgreSQL database is not empty. Restore into a fresh database, or repeat with --replace-existing after taking a separate backup.")

        # Restore media before the database. This avoids restoring database rows
        # whose required media has not yet been copied. The operation is not an
        # atomic cross-system transaction; preserve a separate pre-restore backup.
        if settings.STORAGE_BACKEND == "s3":
            s3_count = self._restore_s3_media(root)
            # Restore legacy local media as well. In particular, older
            # EvidenceFile records reference PRIVATE_MEDIA_ROOT directly.
            local_count = self._restore_local_media(root)
            count = s3_count + local_count
        else:
            count = self._restore_local_media(root)

        if current_db == "sqlite":
            self._restore_sqlite(database_file, replace_existing)
        else:
            self._restore_postgres(database_file, replace_existing)

        self.stdout.write(self.style.SUCCESS(f"Restore completed from {root}"))
        self.stdout.write(f"Database: {current_db}; media objects/files restored: {count}")
        self.stdout.write("Media restore is additive: objects absent from this backup were not deleted.")
