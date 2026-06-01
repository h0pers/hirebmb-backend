from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _

from apps.ai.quotas import AiMetric


class AiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ai"

    def ready(self):
        from apps.payments.registry import QuotaRegistry

        QuotaRegistry.register_metric(
            AiMetric.GENERATIONS,
            _("AI generations"),
        )
