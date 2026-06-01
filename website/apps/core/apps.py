import posthog
from django.apps import AppConfig
from django.conf import settings


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"

    def ready(self):
        from apps.core.admin import register_third_party_admins
        from apps.core.tracking import register_provider
        from apps.core.tracking.providers import LoopsProvider, PostHogProvider

        register_third_party_admins()

        if settings.POSTHOG_API_KEY:
            posthog.api_key = settings.POSTHOG_API_KEY
            posthog.host = settings.POSTHOG_HOST
            register_provider(PostHogProvider())
        else:
            posthog.api_key = "disabled"
            posthog.disabled = True

        if settings.LOOPS_API_KEY:
            register_provider(LoopsProvider())
