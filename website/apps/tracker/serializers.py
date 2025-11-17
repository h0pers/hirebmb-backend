from django.contrib.auth import get_user_model
from rest_framework import serializers
from taggit.serializers import TaggitSerializer, TagListSerializerField

from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
)

User = get_user_model()


class AchievementSerializer(TaggitSerializer, serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    tags = TagListSerializerField()
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Achievement
        fields = "__all__"


class AdminAchievementSerializer(AchievementSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())


class AchievementLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementLink
        fields = "__all__"
        read_only_fields = [
            "achievement",
        ]


class AchievementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementDocument
        fields = "__all__"
        read_only_fields = [
            "achievement",
        ]


class CreateAchievementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementDocument
        exclude = [
            "document",
            "document_text",
        ]
        read_only_fields = [
            "achievement",
        ]


class UpdateAchievementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementDocument
        fields = [
            "name",
        ]


class UploadAchievementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementDocument
        fields = [
            "document",
        ]


class SkillTagAnalyticsSerializer(serializers.Serializer):
    name = serializers.CharField()

    total = serializers.IntegerField()
    completed = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    draft = serializers.IntegerField()
    last_completed = serializers.DateField(allow_null=True)

    completion_rate = serializers.FloatField()
    avg_completion_time_days = serializers.FloatField(allow_null=True)
    recent_activity_date = serializers.DateField(allow_null=True)
    trend_7d = serializers.FloatField()
    trend_30d = serializers.FloatField()


class OverviewAnalyticsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    draft = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    completed = serializers.IntegerField()

    completion_rate = serializers.FloatField()
    avg_completion_time_days = serializers.FloatField(allow_null=True)
    median_completion_time_days = serializers.FloatField(allow_null=True)

    first_achievement_date = serializers.DateField(allow_null=True)
    last_achievement_date = serializers.DateField(allow_null=True)

    streak_days = serializers.IntegerField()
    max_streak_days = serializers.IntegerField()
    completed_last_7_days = serializers.IntegerField()
    completed_last_30_days = serializers.IntegerField()
    velocity_7d = serializers.FloatField()
    velocity_30d = serializers.FloatField()
    active_days_count = serializers.IntegerField()


class TimelineItemSerializer(serializers.Serializer):
    period = serializers.CharField()
    created = serializers.IntegerField()
    completed = serializers.IntegerField()
    created_cumulative = serializers.IntegerField()
    completed_cumulative = serializers.IntegerField()
    completion_rate = serializers.FloatField()


class TimelineAnalyticsSerializer(serializers.Serializer):
    grouping = serializers.CharField()
    items = TimelineItemSerializer(many=True)


class PortfolioProofsStatsSerializer(serializers.Serializer):
    with_documents_only = serializers.IntegerField()
    with_links_only = serializers.IntegerField()
    with_both = serializers.IntegerField()
    without_any = serializers.IntegerField()


class PortfolioFunnelSerializer(serializers.Serializer):
    completed_total = serializers.IntegerField()
    with_any_proof = serializers.IntegerField()
    portfolio_ready = serializers.IntegerField()
    proof_coverage_rate = serializers.FloatField()
    ready_from_proof_rate = serializers.FloatField()


class PortfolioByTypeItemSerializer(serializers.Serializer):
    type = serializers.CharField()
    label = serializers.CharField()
    completed = serializers.IntegerField()
    portfolio_ready = serializers.IntegerField()
    completed_share = serializers.FloatField()
    portfolio_ready_share = serializers.FloatField()


class PortfolioOverviewAnalyticsSerializer(serializers.Serializer):
    total_completed = serializers.IntegerField()
    portfolio_ready_count = serializers.IntegerField()
    portfolio_ready_share = serializers.FloatField()
    proofs = PortfolioProofsStatsSerializer()
    funnel = PortfolioFunnelSerializer()
    by_type = PortfolioByTypeItemSerializer(many=True)


class PeriodSummarySerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    created = serializers.IntegerField()
    completed = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    avg_completion_time_days = serializers.FloatField(allow_null=True)


class PeriodComparisonSerializer(serializers.Serializer):
    current = PeriodSummarySerializer()
    previous = PeriodSummarySerializer()
    completed_diff = serializers.IntegerField()
    completed_diff_percent = serializers.FloatField()
    completion_rate_diff = serializers.FloatField()
