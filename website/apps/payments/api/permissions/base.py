from enum import StrEnum

from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _
from rest_framework.permissions import BasePermission


class Feature(StrEnum):
    # Analytics - granular
    VIEW_ANALYTICS_OVERVIEW = "payments.view_analytics_overview"
    VIEW_ANALYTICS_TIMELINE = "payments.view_analytics_timeline"
    VIEW_ANALYTICS_SKILLS = "payments.view_analytics_skills"
    VIEW_ANALYTICS_PORTFOLIO = "payments.view_analytics_portfolio"
    VIEW_ANALYTICS_COMPARISON = "payments.view_analytics_comparison"
    # Analytics - full access (grants all analytics)
    VIEW_ANALYTICS_FULL = "payments.view_analytics_full"
    # Reports
    GENERATE_REPORT = "payments.generate_report"
    # AI
    CHAT_WITH_AI = "payments.chat_with_ai"
    # Achievements
    CREATE_ACHIEVEMENT = "payments.create_achievement"
    UPLOAD_DOCUMENTS = "payments.upload_documents"
    IMPORT_CV = "payments.import_cv"
    # Career events
    CREATE_CAREER_EVENT = "payments.create_career_event"


class FeaturePermission(BasePermission):
    features: list[Feature] = []
    message = _("Upgrade your plan to access this feature.")

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not cls.features:
            raise ImproperlyConfigured(
                f"{cls.__name__} must define a non-empty `features` list."
            )

    def has_permission(self, request, view):
        return any(request.user.has_perm(f) for f in self.features)
