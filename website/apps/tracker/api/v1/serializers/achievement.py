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
