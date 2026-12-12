import time
from django.core.management.base import BaseCommand
from core.jobs import run_due
class Command(BaseCommand):
    help = "Run due background jobs. Use --loop for the worker process."
    def add_arguments(self, p): p.add_argument("--loop", action="store_true"); p.add_argument("--interval", type=int, default=15)
    def handle(self, *a, loop=False, interval=15, **k):
        while True:
            for r in run_due(): self.stdout.write(f"{r.name}: {r.status} {r.detail}")
            if not loop: break
            time.sleep(interval)
