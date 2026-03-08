"""
Test environment settings.
"""

# Debug mode disabled for tests
DEBUG = False

# Allow all hosts in tests
ALLOWED_HOSTS = ["*"]

# Use a fast hasher for password hashing in tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Insecure secret key for tests
SECRET_KEY = "test-secret-key-not-for-production"

# Disable security features in tests
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0

# Change the default test runner for django_testcontainers_plus
TEST_RUNNER = "django_testcontainers_plus.runner.TestcontainersRunner"

# Email backend for tests (Mailhog)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "localhost"

# Logging for tests - minimal output
LOGGING["loggers"]["django"] = {
    "handlers": ["console"],
    "level": "WARNING",
    "propagate": False,
}

LOGGING["loggers"]["django.request"] = {
    "handlers": ["console"],
    "level": "ERROR",
    "propagate": False,
}

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "test_db",
        "USER": "test_user",
        "PASSWORD": "test_password",
        "HOST": "localhost",
        "PORT": "5432",
    }
}
