"""
Production environment settings.
"""

import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration

from website.settings import env

# Debug mode disabled
DEBUG = False

# Must be configured via environment variable
SECRET_KEY = env.str("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")

FRONTEND_BASE_URL = env.str("FRONTEND_BASE_URL")
GOOGLE_CLIENT_ID = env.str("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = env.str("GOOGLE_CLIENT_SECRET")
STRIPE_SECRET_KEY = env.str("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = env.str("STRIPE_WEBHOOK_SECRET")
ANTHROPIC_API_KEY = env.str("ANTHROPIC_API_KEY")
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Security settings for production
SESSION_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
CSRF_COOKIE_SECURE = True

# HSTS settings
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 7 * 2  # 2 weeks
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Additional security
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# Production logging - include mail_admins handler
LOGGING["handlers"]["mail_admins"] = {
    "level": "ERROR",
    "class": "django.utils.log.AdminEmailHandler",
}

LOGGING["loggers"]["django.request"] = {
    "handlers": ["mail_admins", "console"],
    "level": "ERROR",
    "propagate": False,
}

DJANGO_VITE["default"]["dev_mode"] = False

INSTALLED_APPS = [*INSTALLED_APPS, "anymail"]

EMAIL_BACKEND = "anymail.backends.postmark.EmailBackend"

SERVER_EMAIL = env.str("DJANGO_SERVER_EMAIL")
DEFAULT_FROM_EMAIL = env.str("DJANGO_DEFAULT_FROM_EMAIL", default=SERVER_EMAIL)

ANYMAIL = {
    "POSTMARK_SERVER_TOKEN": env.str("POSTMARK_SERVER_TOKEN"),
}

STORAGES = {
    "default": {
        "BACKEND": "apps.core.storage.MediaStorage",
    },
    "staticfiles": {
        "BACKEND": "apps.core.storage.StaticStorage",
    },
}

AWS_ACCESS_KEY_ID = env.str("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = env.str("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = env.str("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = env.str("AWS_S3_ENDPOINT_URL")
AWS_S3_CUSTOM_DOMAIN = env.str("AWS_S3_CUSTOM_DOMAIN")
AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}

STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/static/"

SENTRY_DSN = env.str("SENTRY_DSN")
LOOPS_API_KEY = env.str("LOOPS_API_KEY")
POSTHOG_API_KEY = env.str("POSTHOG_API_KEY")

sentry_sdk.init(
    dsn=SENTRY_DSN,
    environment="production",
    integrations=[
        DjangoIntegration(
            middleware_spans=True,
            cache_spans=True,
        ),
        RedisIntegration(),
        CeleryIntegration(),
        LoggingIntegration(
            level=None,  # breadcrumbs from all log levels
            event_level=None,  # don't auto-create Sentry events from logs
        ),
    ],
    traces_sample_rate=SENTRY_TRACES_SAMPLE_RATE,
    send_default_pii=True,  # intentional: attaches user id/email to events
    enable_logs=True,
)
