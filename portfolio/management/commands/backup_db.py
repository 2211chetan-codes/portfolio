"""Create a verified online SQLite backup inside a private backup directory."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create and integrity-check a private SQLite database backup."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            help="Optional target file path outside source and static directories.",
        )

    def handle(self, *args, **options):
        db_cfg = settings.DATABASES["default"]
        if db_cfg["ENGINE"] != "django.db.backends.sqlite3":
            raise CommandError("backup_db supports SQLite only; use pg_dump for PostgreSQL.")

        src_path = Path(db_cfg["NAME"])
        if not src_path.exists():
            raise CommandError(f"Database file does not exist: {src_path}")

        if options["output"]:
            dest_path = Path(options["output"]).resolve()
        else:
            backup_dir = Path(settings.DATA_DIR) / "backups"
            backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
            dest_path = (backup_dir / f"portfolio-{stamp}.sqlite3").resolve()

        static_root = Path(settings.STATIC_ROOT).resolve()
        if dest_path.is_relative_to(static_root):
            raise CommandError("Refusing to write a database backup inside STATIC_ROOT.")

        dest_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        src_conn = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
        dest_conn = sqlite3.connect(str(dest_path))
        try:
            src_conn.backup(dest_conn)
            integrity = dest_conn.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            dest_conn.close()
            src_conn.close()

        try:
            dest_path.chmod(0o600)
        except OSError:
            pass

        if integrity != "ok":
            raise CommandError(f"Backup integrity check failed: {integrity}")

        self.stdout.write(self.style.SUCCESS(f"Backup verified (ok): {dest_path}"))
