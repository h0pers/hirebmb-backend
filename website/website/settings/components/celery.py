from celery.schedules import crontab

from website.settings import env

CELERY_BROKER_URL = env.str("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_IMPORTS = ["apps"]
CELERY_IGNORE_RESULT = True
CELERY_TIMEZONE = env.str("CELERY_TIMEZONE", default="UTC")
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERYD_TASK_SOFT_TIME_LIMIT = 300
CELERY_BEAT_SCHEDULE = {
    "flush-expired-tokens": {
        "task": "apps.authentication.tasks.flush_expired_tokens",
        "schedule": crontab(hour=3, minute=0),
    },
    "flush-old-webhook-events": {
        "task": "apps.payments.tasks.flush_old_webhook_events",
        "schedule": crontab(hour=4, minute=0),
    },
}
