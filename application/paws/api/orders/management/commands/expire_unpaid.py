from django.core.management.base import BaseCommand
from orders.services import expire_unpaid_orders   # also runs automatically as a job in `run_jobs`
class Command(BaseCommand):
    help = "Cancel unpaid orders past the window and release their stock (run every few minutes)."
    def add_arguments(self, p): p.add_argument("--minutes", type=int)
    def handle(self, *a, minutes=None, **k): self.stdout.write(f"cancelled {expire_unpaid_orders(minutes)} orders")
