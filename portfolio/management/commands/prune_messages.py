"""Safely report or prune old read contact messages according to retention policy."""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from portfolio.models import Message


class Command(BaseCommand):
    help = "Dry-run or delete read contact messages older than N days."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=180, help="Minimum age in days (default: 180).")
        parser.add_argument("--apply", action="store_true", help="Actually delete matching read messages.")

    def handle(self, *args, **options):
        days = max(1, options["days"])
        cutoff = timezone.now() - timedelta(days=days)
        qs = Message.objects.filter(read=True, received__lt=cutoff)
        count = qs.count()
        if not options["apply"]:
            self.stdout.write(f"Dry run: {count} read message(s) older than {days} days would be deleted.")
            return
        deleted, _ = qs.delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} read message(s) older than {days} days."))
