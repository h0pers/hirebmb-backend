"""
Celery configuration settings.
"""

from website.settings import env

CELERY_BROKER_URL = env.str("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_IMPORTS = ["apps"]
