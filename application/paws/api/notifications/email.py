"""Email provider abstraction. Off until NOTIFY_EMAIL=1 and EMAIL_PROVIDER is chosen. SecondBowl does not bundle any email service:
"smtp" uses whatever SMTP account you configure, "console" prints to the log (development), "django" uses the EMAIL_BACKEND setting."""
from django.conf import settings
from django.core.mail import EmailMessage, get_connection
BACKENDS = {"console": "django.core.mail.backends.console.EmailBackend", "smtp": "django.core.mail.backends.smtp.EmailBackend"}
def email_enabled(): return bool(settings.NOTIFY_EMAIL and settings.EMAIL_PROVIDER in ("console", "smtp", "django"))
def send_email(to, subject, body):
    """Raises on failure so callers can retry."""
    if not email_enabled(): raise RuntimeError("email is not enabled")
    backend = settings.EMAIL_BACKEND if settings.EMAIL_PROVIDER == "django" else BACKENDS[settings.EMAIL_PROVIDER]
    with get_connection(backend=backend) as conn: EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, [to], connection=conn).send(fail_silently=False)
