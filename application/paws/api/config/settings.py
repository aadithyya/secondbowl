import os, pathlib
from urllib.parse import unquote, urlparse
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if h.strip()]
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
                  "rest_framework", "core", "shelters", "providers", "food", "orders", "receipts", "accounts", "onboarding", "platform_admin", "notifications", "assets"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware",
              "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
              "django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF = "config.urls"
_url = os.environ.get("DATABASE_URL", "")
if _url.startswith("postgres"):
    u = urlparse(_url)
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": unquote(u.path[1:]), "USER": unquote(u.username or ""),
                             "PASSWORD": unquote(u.password or ""), "HOST": u.hostname, "PORT": u.port or 5432}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
                  "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"]}
# Money is integer paise. Fees/tax are ASSUMPTIONS pending business and tax advice.
PAYMENT_GATEWAY = os.environ.get("PAYMENT_GATEWAY", "test")   # "test" = fake gateway, not a real payment
FULFILLMENT_FEES_PAISE = {"SHELTER_PICKUP": 0, "DIRECT_DELIVERY": 4000, "MANUAL": 0}
TAX_RATE_PERCENT = 0
# Private evidence storage (local dir in development; S3-compatible in production). Never served statically.
# MEDIA_ROOT_DIR lets the container mount persistent volumes at /data (see api/Dockerfile and docker-compose.yml).
_MEDIA_ROOT = pathlib.Path(os.environ.get("MEDIA_ROOT_DIR", BASE_DIR))
PRIVATE_MEDIA_ROOT = _MEDIA_ROOT / "private_media"
PUBLIC_MEDIA_ROOT = _MEDIA_ROOT / "public_media"   # shelter and food photos only; served by /media/ (put a CDN or nginx in front in production)
EVIDENCE_MAX_BYTES = 5 * 1024 * 1024
EVIDENCE_MAX_FILES = 5
EVIDENCE_URL_TTL_SECONDS = 600
AUTH_PASSWORD_VALIDATORS = [{"NAME": f"django.contrib.auth.password_validation.{n}"} for n in
    ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")]

REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {"auth": "10/min", "orders": "60/hour", "uploads": "30/hour"}
# NOTE: throttle counters live in Django's default local-memory cache = per process. Use a shared cache before running several workers.
PAYMENT_WEBHOOK_SECRET = os.environ.get("PAYMENT_WEBHOOK_SECRET", "")   # empty = webhook disabled
UNPAID_ORDER_MINUTES = 30
LOGGING = {"version": 1, "disable_existing_loggers": False,
    "formatters": {"json": {"()": "core.logging.JsonFormatter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")}}
# The browser talks to Next.js, which proxies /api to Django, so Django sees a different Host than the page's Origin: trust the web origin explicitly.
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000" if DEBUG else "").split(",") if o.strip()]
PRODUCTION = os.environ.get("DJANGO_ENV") == "production"
if PRODUCTION:
    from django.core.exceptions import ImproperlyConfigured
    if not os.environ.get("DJANGO_SECRET_KEY"): raise ImproperlyConfigured("DJANGO_SECRET_KEY is required in production")
    DEBUG = False
    SECURE_SSL_REDIRECT = True; SESSION_COOKIE_SECURE = True; CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000; SECURE_HSTS_INCLUDE_SUBDOMAINS = True; SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True; X_FRAME_OPTIONS = "DENY"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
    ALLOW_DEMO_ORDERS = False
    # Private evidence must live on persistent, backed-up storage in production: refuse to start on the local disk.
    if os.environ.get("STORAGE_BACKEND", "local") != "s3":
        raise ImproperlyConfigured("STORAGE_BACKEND=s3 is required in production (local disk is not persistent or backed up)")

# Email is off until a provider exists. In-app notifications always work. Set NOTIFY_EMAIL=1 plus EMAIL_* variables to switch email on.
NOTIFY_EMAIL = os.environ.get("NOTIFY_EMAIL") == "1"
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "SecondBowl <no-reply@secondbowl.invalid>")
SITE_URL = os.environ.get("SITE_URL", "http://127.0.0.1:3000")

# ---- Phase 3: storage, demo data, email provider, jobs, error reporting
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local")            # "local" for development, "s3" for any S3-compatible bucket
S3_BUCKET = os.environ.get("S3_BUCKET", ""); S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL", ""); S3_REGION = os.environ.get("S3_REGION", "")
S3_ACCESS_KEY_ID = os.environ.get("S3_ACCESS_KEY_ID", ""); S3_SECRET_ACCESS_KEY = os.environ.get("S3_SECRET_ACCESS_KEY", "")
S3_PUBLIC_BASE_URL = os.environ.get("S3_PUBLIC_BASE_URL", "")           # public bucket or CDN address that serves keys under public/
S3_PRIVATE_URL_TTL = 300

# Fail early on incomplete object-storage configuration. IAM/task roles are
# supported, so access-key credentials may both be empty, but never half-set.
if STORAGE_BACKEND == "s3":
    from django.core.exceptions import ImproperlyConfigured
    if not S3_BUCKET:
        raise ImproperlyConfigured("S3_BUCKET is required when STORAGE_BACKEND=s3")
    if not S3_PUBLIC_BASE_URL:
        raise ImproperlyConfigured("S3_PUBLIC_BASE_URL is required when STORAGE_BACKEND=s3")
    _public_media_url = urlparse(S3_PUBLIC_BASE_URL)
    if not _public_media_url.scheme or not _public_media_url.netloc:
        raise ImproperlyConfigured("S3_PUBLIC_BASE_URL must be an absolute URL")
    if bool(S3_ACCESS_KEY_ID) != bool(S3_SECRET_ACCESS_KEY):
        raise ImproperlyConfigured("Set both S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY, or leave both empty to use an instance role")
    if not (S3_REGION or os.environ.get("AWS_DEFAULT_REGION")):
        raise ImproperlyConfigured("S3_REGION (or AWS_DEFAULT_REGION) is required for S3 storage")

# Demo shelters and demo food can be browsed and ordered only where this is on. It is always off in production:
# this is the only assignment that reads the environment, and the production block below forces it to False afterwards,
# so an ALLOW_DEMO_ORDERS variable can never re-enable demo orders there.
ALLOW_DEMO_ORDERS = os.environ.get("ALLOW_DEMO_ORDERS", "1" if DEBUG else "0") == "1" and not PRODUCTION
# Email stays off until NOTIFY_EMAIL=1 and an EMAIL_PROVIDER is chosen: "smtp" (real credentials), "console" (development) or "django" (whatever EMAIL_BACKEND says).
EMAIL_PROVIDER = os.environ.get("EMAIL_PROVIDER", "")
EMAIL_HOST = os.environ.get("EMAIL_HOST", ""); EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587")); EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", ""); EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
ERROR_REPORTER = os.environ.get("ERROR_REPORTER", "")                    # dotted path to a callable(exc, **context); logging only when empty

# Deployment guardrails. Configuration errors should stop startup rather than
# silently run a production instance with development credentials or defaults.
if PRODUCTION:
    from django.core.exceptions import ImproperlyConfigured
    _secret = os.environ.get("DJANGO_SECRET_KEY", "")
    _secret_l = _secret.strip().lower()
    _placeholder_markers = ("change-me", "changeme", "placeholder", "replace-me", "your-secret", "dev-only", "example-secret")
    if len(_secret) < 50 or any(marker in _secret_l for marker in _placeholder_markers):
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be at least 50 characters and must not contain known placeholder values; generate it randomly and store it in a secret manager")

    if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        raise ImproperlyConfigured("PostgreSQL is required when DJANGO_ENV=production")
    _db_password = str(DATABASES["default"].get("PASSWORD") or "")
    if len(_db_password) < 20 or _db_password.lower() in {"paws", "postgres", "password", "changeme", "change-me"}:
        raise ImproperlyConfigured("Production PostgreSQL credentials must not use example/default passwords and must have a password of at least 20 characters")

    _hosts = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
    if not _hosts or "*" in _hosts or not any(h not in {"localhost", "127.0.0.1", "api"} for h in _hosts):
        raise ImproperlyConfigured("Set ALLOWED_HOSTS to the real public production hostnames (and the internal API hostname if used); wildcard and localhost-only values are not allowed")
    # The container healthcheck probes loopback directly. Keep these local
    # Host values accepted without requiring operators to expose them publicly.
    ALLOWED_HOSTS = list(dict.fromkeys([*ALLOWED_HOSTS, "127.0.0.1", "localhost"]))
    _origins = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
    if not _origins or any(urlparse(o).scheme != "https" or not urlparse(o).netloc for o in _origins):
        raise ImproperlyConfigured("Set CSRF_TRUSTED_ORIGINS to one or more HTTPS production origins")
    _site = urlparse(os.environ.get("SITE_URL", ""))
    if _site.scheme != "https" or not _site.netloc:
        raise ImproperlyConfigured("SITE_URL must be the public HTTPS application URL in production")
    if urlparse(S3_PUBLIC_BASE_URL).scheme != "https":
        raise ImproperlyConfigured("S3_PUBLIC_BASE_URL must use HTTPS in production")
    if S3_ENDPOINT_URL and (urlparse(S3_ENDPOINT_URL).scheme != "https" or not urlparse(S3_ENDPOINT_URL).netloc):
        raise ImproperlyConfigured("S3_ENDPOINT_URL must use HTTPS in production")
    if NOTIFY_EMAIL:
        if EMAIL_PROVIDER != "smtp":
            raise ImproperlyConfigured("Production email requires EMAIL_PROVIDER=smtp; console and unspecified backends are development-only")
        if not (EMAIL_HOST and EMAIL_HOST_USER and EMAIL_HOST_PASSWORD):
            raise ImproperlyConfigured("Production email is enabled but EMAIL_HOST, EMAIL_HOST_USER or EMAIL_HOST_PASSWORD is missing")
        if "@" not in DEFAULT_FROM_EMAIL or ".invalid" in DEFAULT_FROM_EMAIL.lower():
            raise ImproperlyConfigured("Set DEFAULT_FROM_EMAIL to a sender address on a domain verified with the email provider")

