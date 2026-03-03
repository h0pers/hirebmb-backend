"""
Celery configuration settings.
"""

from website.settings import env

# Celery settings
CELERY_BROKER_URL = env.str("REDIS_URL")
CELERY_RESULT_BACKEND = env.str("REDIS_URL")
CELERY_IMPORTS = ["apps"]
