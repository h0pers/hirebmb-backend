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

# Security settings for production
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)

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

DJANGO_VITE["default"]["dev_mode"] = DEBUG

sentry_sdk.init(
    dsn=env.str("SENTRY_DSN"),  # required - raises at startup if missing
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
    traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.1),
    send_default_pii=True,  # intentional: attaches user id/email to events
    enable_logs=True,
)
