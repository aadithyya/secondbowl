"""One place to report unexpected failures. Logs always; also calls a hook if ERROR_REPORTER names one (for example a small wrapper around an error-tracking service once an account exists)."""
import logging
from importlib import import_module
from django.conf import settings
log = logging.getLogger("secondbowl.errors")
def report(exc, **context):
    log.error("unexpected failure: %s", exc, exc_info=exc, extra={f"x_{k}": v for k, v in context.items()})
    path = getattr(settings, "ERROR_REPORTER", "")
    if path:
        try:
            mod, fn = path.rsplit(".", 1); getattr(import_module(mod), fn)(exc, **context)
        except Exception: log.exception("error reporter failed")
