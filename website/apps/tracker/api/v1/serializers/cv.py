from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from apps.core.validators import MaxFileSizeValidator
from apps.tracker.models import Achievement, CareerEvent

_MAX_CV_SIZE = 5 * 1024 * 1024  # 5 MB


class CVUploadSerializer(serializers.Serializer):
    file = serializers.FileField(
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf"]),
            MaxFileSizeValidator(_MAX_CV_SIZE),
        ]
    )


class CVAchievementSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField(default="")
    type = serializers.ChoiceField(choices=Achievement.Type.choices)
    status = serializers.ChoiceField(choices=Achievement.Status.choices)
    tags = serializers.ListField(child=serializers.CharField(), default=list)
    completion_date = serializers.CharField(allow_null=True, default=None)


class CVCareerEventSerializer(serializers.Serializer):
    title = serializers.CharField()
    organization = serializers.CharField(default="")
    type = serializers.ChoiceField(choices=CareerEvent.Type.choices)
    start_date = serializers.CharField(allow_null=True, default=None)
    end_date = serializers.CharField(allow_null=True, default=None)
    achievements = CVAchievementSerializer(many=True)


class CVParseResultSerializer(serializers.Serializer):
    career_events = CVCareerEventSerializer(many=True)
    unassigned_achievements = CVAchievementSerializer(many=True)


class CVImportResultSerializer(serializers.Serializer):
    imported = serializers.IntegerField()
