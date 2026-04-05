from rest_framework import serializers
from taggit.serializers import TaggitSerializer, TagListSerializerField

from apps.tracker.models import Achievement, CareerEvent, Report


class ReportAchievementSerializer(TaggitSerializer, serializers.ModelSerializer):
    """Read-only achievement snapshot used inside a report."""

    type_label = serializers.CharField(source="get_type_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    tags = TagListSerializerField()

    class Meta:
        model = Achievement
        fields = [
            "id",
            "name",
            "description",
            "type",
            "type_label",
            "status",
            "status_label",
            "completion_date",
            "tags",
        ]


class ReportCareerEventSerializer(serializers.ModelSerializer):
    """Read-only career event snapshot with its achievements nested."""

    type_label = serializers.CharField(source="get_type_display", read_only=True)
    is_current = serializers.BooleanField(read_only=True)
    achievements = ReportAchievementSerializer(many=True, read_only=True)

    class Meta:
        model = CareerEvent
        fields = [
            "id",
            "title",
            "organization",
            "type",
            "type_label",
            "start_date",
            "end_date",
            "is_current",
            "achievements",
        ]


class ReportSummarySerializer(serializers.Serializer):
    total = serializers.IntegerField()
    completed = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    draft = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    avg_completion_time_days = serializers.FloatField(allow_null=True)
    by_type = serializers.DictField(child=serializers.IntegerField())
    top_tags = serializers.ListField(child=serializers.CharField())


class ReportSnapshotSerializer(serializers.Serializer):
    summary = ReportSummarySerializer()
    timeline = serializers.DictField()
    career_events = ReportCareerEventSerializer(many=True)
    unassigned = ReportAchievementSerializer(many=True)


class ReportSerializer(serializers.ModelSerializer):
    snapshot = ReportSnapshotSerializer(read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "title",
            "period_start",
            "period_end",
            "status",
            "snapshot",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "snapshot", "created_at", "updated_at"]


class ReportCreateSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Report
        fields = ["user", "title", "period_start", "period_end"]

    def validate(self, attrs):
        if attrs["period_end"] < attrs["period_start"]:
            raise serializers.ValidationError(
                {"period_end": "End date must be after start date."}
            )
        return attrs
