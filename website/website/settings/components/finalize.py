# django-cleanup must always be the last installed app (docs requirement).
# This file is loaded after all components and the environment file.
INSTALLED_APPS = [*INSTALLED_APPS, "django_cleanup.apps.CleanupConfig"]
