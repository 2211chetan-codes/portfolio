import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
default_data = Path(os.getenv("LOCALAPPDATA", Path.home() / ".local/share")) / "ChetanPortfolio"
DATA_DIR = Path(os.getenv("PORTFOLIO_DATA", default_data))
DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)

# Use one persistent key per installation. Never bundle it with the project.
key_path = DATA_DIR / "django.key"
if not key_path.exists():
    try:
        with key_path.open("x", encoding="ascii") as stream:
            key_path.chmod(0o600)
            stream.write(secrets.token_urlsafe(64))
    except FileExistsError:
        pass
SECRET_KEY = key_path.read_text(encoding="ascii").strip()
DEBUG = False
ALLOWED_HOSTS = os.getenv("PORTFOLIO_HOSTS", "127.0.0.1,localhost").split(",")
ROOT_URLCONF = "portfolio.urls"
WSGI_APPLICATION = "portfolio.wsgi.application"
TIME_ZONE = "Asia/Kolkata"
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static", ("cv", BASE_DIR / "output" / "pdf")]
STATIC_ROOT = DATA_DIR / "staticfiles"
WHITENOISE_MAX_AGE = 0
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = os.getenv("PORTFOLIO_HTTPS") == "1"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 262144
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "portfolio.sqlite3",
        "OPTIONS": {"timeout": 10, "transaction_mode": "IMMEDIATE"},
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
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + name}
    for name in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]
