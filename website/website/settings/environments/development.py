"""
Development environment settings.
"""

import socket
from datetime import timedelta

from website.settings import env

# Debug mode enabled
DEBUG = True

# Allow all hosts in development
ALLOWED_HOSTS = ["*"]

# Internal IPs for debug toolbar
try:
    hostname, _, ips = socket.gethostbyname_ex(socket.gethostname())
    INTERNAL_IPS = [ip[:-1] + "1" for ip in ips] + ["127.0.0.1", "10.0.2.2"]
except Exception:
    INTERNAL_IPS = ["127.0.0.1", "10.0.2.2"]

# Insecure secret key for development only
SECRET_KEY = env.str(
    "DJANGO_SECRET_KEY",
    default="django-insecure-0eikswwglid=ukts4l2_b=676m!-q_%154%2z@&l3)n6)cp3#c",
)

# Disable security features in development
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0

# Email backend for development (prints to console)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Enable django-silk only in Debug mode
INSTALLED_APPS = [
    "daphne",
    *INSTALLED_APPS,
    "silk",
]

# Activate django-silk middleware only in Debug mode
# The order of SilkyMiddleware middleware is sensitive (https://github.com/jazzband/django-silk?tab=readme-ov-file#installation)
MIDDLEWARE = [
    "silk.middleware.SilkyMiddleware",
    *MIDDLEWARE,
]

# Update logging for development - remove mail_admins
LOGGING["loggers"]["django.request"] = {
    "handlers": ["console"],
    "level": "ERROR",
    "propagate": False,
}

SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"] = timedelta(days=365)
SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"] = timedelta(days=365)

DJANGO_VITE["default"]["dev_mode"] = DEBUG
