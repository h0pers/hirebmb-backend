from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _

from apps.tracker.quotas import TrackerMetric


class TrackerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tracker"

    def ready(self):
        from apps.payments.registry import QuotaRegistry

        QuotaRegistry.register_metric(
            TrackerMetric.ACHIEVEMENTS,
            _("Achievements"),
        )
        QuotaRegistry.register_metric(
            TrackerMetric.CAREER_EVENTS,
            _("Career events"),
        )
        QuotaRegistry.register_metric(TrackerMetric.REPORTS, _("Reports"))
        QuotaRegistry.register_metric(TrackerMetric.CV_IMPORTS, _("CV imports"))
        QuotaRegistry.register_live_counter(
            TrackerMetric.ACHIEVEMENTS,
            lambda user: user.tracker_achievements.count(),
        )
        QuotaRegistry.register_live_counter(
            TrackerMetric.CAREER_EVENTS,
            lambda user: user.career_events.count(),
        )
