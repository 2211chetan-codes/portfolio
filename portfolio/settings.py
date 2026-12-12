import logging
import os
import secrets
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = os.getenv("VERCEL") == "1" or bool(os.getenv("VERCEL_ENV"))

if IS_VERCEL:
    default_data = Path("/tmp/ChetanPortfolio")
else:
    default_data = Path(os.getenv("LOCALAPPDATA", Path.home() / ".local/share")) / "ChetanPortfolio"

DATA_DIR = Path(os.getenv("PORTFOLIO_DATA", default_data))


def _ensure_data_dir():
    """Create DATA_DIR lazily only when local file storage is needed."""
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)


def _load_secret_key():
    """Load SECRET_KEY from environment in hosted setups or external DATA_DIR/django.key locally."""
    env_secret = (os.getenv("PORTFOLIO_SECRET_KEY") or os.getenv("SECRET_KEY") or "").strip()
    if env_secret:
        if len(env_secret) < 32:
            raise ImproperlyConfigured("PORTFOLIO_SECRET_KEY must be at least 32 characters long.")
        return env_secret
    if IS_VERCEL and os.getenv("VERCEL_ENV") in {"production", "preview"}:
        logging.getLogger("django.security").warning(
            "PORTFOLIO_SECRET_KEY is unset on Vercel; falling back to ephemeral /tmp key."
        )
    _ensure_data_dir()
    key_path = DATA_DIR / "django.key"
    if not key_path.exists():
        try:
            with key_path.open("x", encoding="ascii") as stream:
                key_path.chmod(0o600)
                stream.write(secrets.token_urlsafe(64))
        except FileExistsError:
            pass
    return key_path.read_text(encoding="ascii").strip()


def _parse_database():
    """Configure PostgreSQL when DATABASE_URL/POSTGRES_URL is supplied, otherwise local SQLite."""
    use_direct = os.getenv("PORTFOLIO_DIRECT_DB") == "1"
    db_url = (
        (os.getenv("DATABASE_URL_UNPOOLED") or os.getenv("POSTGRES_URL_NON_POOLING") or "")
        if use_direct
        else ""
    ) or (
        os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_URL")
        or os.getenv("POSTGRES_PRISMA_URL")
        or ""
    )
    db_url = db_url.strip()
    if db_url.startswith(("postgres://", "postgresql://")):
        parsed = urlparse(db_url)
        query_params = parse_qs(parsed.query)
        sslmode = query_params.get("sslmode", [os.getenv("PORTFOLIO_DB_SSLMODE", "require")])[0]
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": parsed.path.lstrip("/"),
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "",
            "PORT": str(parsed.port or 5432),
            "CONN_MAX_AGE": 0 if IS_VERCEL else int(os.getenv("PORTFOLIO_DB_CONN_MAX_AGE", "60")),
            "DISABLE_SERVER_SIDE_CURSORS": IS_VERCEL or os.getenv("PORTFOLIO_DB_POOL") == "1",
            "OPTIONS": {"sslmode": sslmode},
        }
    _ensure_data_dir()
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "portfolio.sqlite3",
        "OPTIONS": {
            "timeout": 10,
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
        },
    }


SECRET_KEY = _load_secret_key()
DEBUG = False

def _clean_host(value):
    """Extract bare hostname from host strings or URLs."""
    text = (value or "").strip()
    if not text:
        return ""
    if "://" in text:
        return (urlparse(text).hostname or "").strip()
    return text.split("/")[0].strip()


_base_hosts = [
    h for h in (_clean_host(item) for item in os.getenv("PORTFOLIO_HOSTS", "127.0.0.1,localhost").split(",")) if h
]
_vercel_hosts = [
    h for h in (
        _clean_host(os.getenv(var, ""))
        for var in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")
    ) if h
] if IS_VERCEL else []

ALLOWED_HOSTS = list(dict.fromkeys(_base_hosts + _vercel_hosts)) or ["127.0.0.1", "localhost"]

HTTPS_ENABLED = os.getenv("PORTFOLIO_HTTPS") == "1" or IS_VERCEL
TRUSTED_PROXY_COUNT = max(
    0,
    int(os.getenv("PORTFOLIO_TRUSTED_PROXIES", "1" if IS_VERCEL else "0")),
)

ROOT_URLCONF = "portfolio.urls"
WSGI_APPLICATION = "portfolio.wsgi.application"
TIME_ZONE = "Asia/Kolkata"
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static", ("cv", BASE_DIR / "output" / "pdf")]
_default_static_root = BASE_DIR / "staticfiles" if IS_VERCEL else DATA_DIR / "staticfiles"
STATIC_ROOT = Path(os.getenv("PORTFOLIO_STATIC_ROOT", _default_static_root))
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
WHITENOISE_MAX_AGE = 86400


def _whitenoise_headers(headers, path, url):
    if "/cv/" in url:
        headers["Cache-Control"] = "public, max-age=60, must-revalidate"
    elif "/assets/" in url:
        headers["Cache-Control"] = "public, max-age=2592000"


WHITENOISE_ADD_HEADERS_FUNCTION = _whitenoise_headers

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = HTTPS_ENABLED
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 262144

if HTTPS_ENABLED:
    # Trust X-Forwarded-Proto only when behind a configured trusted reverse proxy.
    if TRUSTED_PROXY_COUNT > 0 or os.getenv("PORTFOLIO_PROXY_SSL_HEADER") == "1":
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = os.getenv("PORTFOLIO_SSL_REDIRECT", "1") == "1"
    SECURE_REDIRECT_EXEMPT = [r"^health/$"]
    # Start with a short HSTS policy (3600s) and leave subdomains/preload off until reviewed.
    SECURE_HSTS_SECONDS = int(os.getenv("PORTFOLIO_HSTS_SECONDS", "3600"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("PORTFOLIO_HSTS_INCLUDE_SUBDOMAINS") == "1"
    SECURE_HSTS_PRELOAD = os.getenv("PORTFOLIO_HSTS_PRELOAD") == "1"
    default_origins = [
        f"https://{host}"
        for host in ALLOWED_HOSTS
        if host != "*" and not host.startswith(".")
    ]
    extra_origins = [
        origin.strip()
        for origin in os.getenv("PORTFOLIO_CSRF_ORIGINS", "").split(",")
        if origin.strip()
    ]
    CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(default_origins + extra_origins))

SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:"],
    "font-src": [CSP.SELF],
    "connect-src": [
        CSP.SELF,
        "https://geocoding-api.open-meteo.com",
        "https://api.open-meteo.com",
    ],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
    "form-action": [CSP.SELF],
}

DATABASES = {"default": _parse_database()}

REDIS_URL = (
    os.getenv("PORTFOLIO_REDIS_URL")
    or os.getenv("REDIS_URL")
    or os.getenv("KV_URL")
    or ""
).strip()
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "portfolio",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "portfolio.middleware.SecurityAndRateLimitMiddleware",
]

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "django.template.context_processors.csp",
    ]},
}]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + name}
    for name in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[%(asctime)s] %(levelname)s %(name)s: %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.security": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "portfolio": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
