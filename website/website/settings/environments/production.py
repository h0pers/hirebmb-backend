"""
Production environment settings.
"""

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
