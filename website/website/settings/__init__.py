"""
Django settings module using django-environ and django-split-settings.

This module loads environment variables and splits settings into logical components.
Environment is selected via DJANGO_ENV variable: development, production, or test.
"""

from pathlib import Path

import environ
from split_settings.tools import include

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Initialize django-environ
env = environ.Env()

# Read .env file if it exists
ENV_FILE = BASE_DIR.parent / ".env"
if ENV_FILE.exists():
    environ.Env.read_env(str(ENV_FILE))

# Determine which environment to use
DJANGO_ENV = env.str("DJANGO_ENV", default="development")

# Component settings (shared across all environments)
components = [
    "components/base.py",
    "components/database.py",
    "components/cache.py",
    "components/security.py",
    "components/email.py",
    "components/logging.py",
    "components/auth.py",
    "components/rest_framework.py",
    "components/celery.py",
    "components/stripe.py",
    "components/plans.py",
    "components/analytics.py",
    "components/vite.py",
    "components/ai.py",
]

# Environment-specific settings
environment = f"environments/{DJANGO_ENV}.py"

# Include all settings
include(*components, environment, "components/finalize.py")
