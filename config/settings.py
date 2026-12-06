"""
Django settings for config project.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from django.contrib.messages import constants as message_constants
from django.core.exceptions import ImproperlyConfigured

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Render sets RENDER=true on every service, so this is True only on the live site.
IS_PRODUCTION = bool(os.getenv("RENDER"))
RENDER_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME", "")


def env_list(name, default=""):
    """Reads a comma-separated environment variable into a list."""
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# Secrets and environment-specific values come from environment variables
# (the .env file locally, the hosting platform's settings online).
SECRET_KEY = os.getenv("SECRET_KEY")

# DEBUG is OFF unless the environment explicitly says DEBUG=True
DEBUG = os.getenv("DEBUG", "False").strip().lower() == "true"

if not DEBUG and not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be set when DEBUG is off.")

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = ["https://*.app.github.dev"] + env_list("CSRF_TRUSTED_ORIGINS")

if not IS_PRODUCTION:
    # Codespaces' port forwarding can make the browser's Origin look like localhost.
    CSRF_TRUSTED_ORIGINS += ["http://localhost:8000", "http://127.0.0.1:8000"]

if RENDER_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOSTNAME}")


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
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

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "accounts.context_processors.theme",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database: Supabase PostgreSQL (credentials come from environment variables)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME"),
        "USER": os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST"),
        "PORT": os.getenv("DB_PORT"),
        "OPTIONS": {"sslmode": "require"},
    }
}


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (served by WhiteNoise after `collectstatic`)

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}


# Media files (uploaded sounds and profile photos)

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Supabase Storage (S3-compatible). Turned on with USE_SUPABASE_STORAGE=True.
# It is always off while running the automated tests, so tests never write
# files into the real bucket.
USE_SUPABASE_STORAGE = (
    os.getenv("USE_SUPABASE_STORAGE", "False").strip().lower() == "true"
    and "test" not in sys.argv
)

if USE_SUPABASE_STORAGE:
    _required = [
        "SUPABASE_S3_ENDPOINT",
        "SUPABASE_S3_ACCESS_KEY_ID",
        "SUPABASE_S3_SECRET_ACCESS_KEY",
        "SUPABASE_STORAGE_BUCKET",
        "SUPABASE_PUBLIC_URL",
    ]
    _missing = [name for name in _required if not os.getenv(name)]
    if _missing:
        raise ImproperlyConfigured(
            "USE_SUPABASE_STORAGE is on but these are missing: " + ", ".join(_missing)
        )

    # Some S3-compatible services reject boto3's newer default checksum headers.
    os.environ.setdefault("AWS_REQUEST_CHECKSUM_CALCULATION", "when_required")
    os.environ.setdefault("AWS_RESPONSE_CHECKSUM_VALIDATION", "when_required")

    SUPABASE_PUBLIC_URL = os.getenv("SUPABASE_PUBLIC_URL").rstrip("/")

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": os.getenv("SUPABASE_STORAGE_BUCKET"),
            "endpoint_url": os.getenv("SUPABASE_S3_ENDPOINT"),
            "region_name": os.getenv("SUPABASE_S3_REGION", "ap-southeast-2"),
            "access_key": os.getenv("SUPABASE_S3_ACCESS_KEY_ID"),
            "secret_key": os.getenv("SUPABASE_S3_SECRET_ACCESS_KEY"),
            "addressing_style": "path",
            "signature_version": "s3v4",
            "querystring_auth": False,  # the bucket is public, so plain links work
            "default_acl": None,
            "file_overwrite": False,  # never replace a file that has the same name
            "custom_domain": SUPABASE_PUBLIC_URL.replace("https://", "", 1),
            "url_protocol": "https:",
        },
    }
    MEDIA_URL = f"{SUPABASE_PUBLIC_URL}/"


# Email

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}


# Login / logout redirects

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"


# Show error messages as Bootstrap red alerts

MESSAGE_TAGS = {
    message_constants.ERROR: "danger",
}


# HTTPS and cookie security (only on the live site)

if IS_PRODUCTION:
    # Render terminates HTTPS and tells Django which protocol the visitor used.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600  # one hour; raise later once everything works

    # NOIZE sends no email. This swaps the development-only console backend
    # for a production-ready one so Django's deployment check stays clean.
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        },
    }


# Logging: send errors to the console so they show up in Render's log viewer

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}


# Test runner that keeps the test database (Supabase pooler cannot drop it)
TEST_RUNNER = "config.test_runner.KeepDBRunner"