from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from taggit.serializers import TaggitSerializer, TagListSerializerField

from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    CareerEvent,
)

from .career_event import CareerEventInlineSerializer

User = get_user_model()


class AchievementSerializer(TaggitSerializer, serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    tags = TagListSerializerField()
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    career_event = serializers.PrimaryKeyRelatedField(
        required=False,
        allow_null=True,
        write_only=True,
        queryset=CareerEvent.objects.all(),
    )
    career_event_detail = CareerEventInlineSerializer(
        source="career_event", read_only=True
    )

    def validate(self, attrs):
        instance = self.instance

        other_type_name = attrs.get(
            "other_type_name", getattr(instance, "other_type_name", "")
        )
        type_ = attrs.get("type", getattr(instance, "type", None))
        status = attrs.get("status", getattr(instance, "status", None))
        completion_date = attrs.get(
            "completion_date", getattr(instance, "completion_date", None)
        )

        if other_type_name and type_ != Achievement.Type.OTHER:
            raise serializers.ValidationError(
                {
                    "other_type_name": _(
                        "Other type name is allowed only for 'Other' type"
                    )
                }
            )

        is_completed = status == Achievement.Status.COMPLETED
        if is_completed and not completion_date:
            raise serializers.ValidationError(
                {
                    "completion_date": _(
                        "Completion date is required when status is completed"
                    )
                }
            )
        if not is_completed and completion_date:
            raise serializers.ValidationError(
                {
                    "completion_date": _(
                        "Completion date can be set only when status is completed"
                    )
                }
            )

        return attrs

    class Meta:
        model = Achievement
        fields = [
            "id",
            "user",
            "name",
            "description",
            "description_html",
            "status",
            "status_label",
            "type",
            "type_label",
            "other_type_name",
            "tags",
            "completion_date",
            "career_event",
            "career_event_detail",
            "created_at",
            "updated_at",
        ]


class AdminAchievementSerializer(AchievementSerializer):
    user = serializers.PrimaryKeyRelatedField(
        required=False,
        default=serializers.CurrentUserDefault(),
        queryset=User.objects.all(),
    )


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
