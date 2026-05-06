from django.conf import settings

from apps.tracker.models import Achievement

from .base import Feature, FeaturePermission


class CanUploadDocuments(FeaturePermission):
    features = [Feature.UPLOAD_DOCUMENTS]


class CanParseCV(FeaturePermission):
    features = [Feature.PARSE_CV]


class AchievementQuotaPermission(FeaturePermission):
    features = [Feature.CREATE_ACHIEVEMENT_UNLIMITED]

    def has_permission(self, request, view):
        # Unlimited plan - skip quota check
        if super().has_permission(request, view):
            return True
        # Free tier - allow up to the limit
        count = Achievement.objects.filter(user=request.user).count()
        return count < settings.FREE_TIER_ACHIEVEMENT_LIMIT
