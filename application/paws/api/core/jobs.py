"""Small background-task layer: named jobs, run on a schedule by `python manage.py run_jobs`. Needs no broker. Jobs must be safe to repeat."""
from datetime import timedelta
from django.utils import timezone
from .errors import report
JOBS = {}   # name -> (function, every_seconds)
def job(name, every_seconds):
    def wrap(fn): JOBS[name] = (fn, every_seconds); return fn
    return wrap
@job("expire_unpaid_orders", 300)
def _expire():
    from orders.services import expire_unpaid_orders
    return f"cancelled {expire_unpaid_orders()} orders"
@job("deliver_notification_emails", 30)
def _deliver():
    from notifications.services import deliver_pending
    r = deliver_pending(); return f"sent {r['sent']}, failed {r['failed']}"
@job("purge_old_records", 86400)
def _purge():
    from assets.models import MediaAsset
    from core.models import JobRun
    cutoff = timezone.now() - timedelta(days=90)
    a = MediaAsset.objects.filter(status__in=["REMOVED", "REJECTED"], created_at__lt=cutoff).delete()[0]; j = JobRun.objects.filter(started_at__lt=cutoff).delete()[0]
    return f"removed {a} old photo records and {j} job logs"
def run_one(name, now=None):
    from .models import JobRun
    fn, _ = JOBS[name]; now = now or timezone.now(); run = JobRun.objects.create(name=name, started_at=now)
    try: run.detail = str(fn() or "")[:300]; run.status = "ok"
    except Exception as e: run.status, run.detail = "error", str(e)[:300]; report(e, job=name)
    run.finished_at = timezone.now(); run.save(); return run
def run_due(now=None):
    from .models import JobRun
    now = now or timezone.now(); ran = []
    for name, (_, every) in JOBS.items():
        last = JobRun.objects.filter(name=name).order_by("-started_at").first()
        if not last or now - last.started_at >= timedelta(seconds=every): ran.append(run_one(name, now))
    return ran
def health():
    """Last run of every job, and whether it looks overdue (a stopped worker shows up here)."""
    from .models import JobRun
    now = timezone.now(); out = []
    for name, (_, every) in JOBS.items():
        last = JobRun.objects.filter(name=name).order_by("-started_at").first()
        out.append({"name": name, "every_seconds": every, "last_run": last.started_at if last else None, "status": last.status if last else "never",
                    "detail": last.detail if last else "", "overdue": (not last) or (now - last.started_at) > timedelta(seconds=every * 3 + 60)})
    return out
