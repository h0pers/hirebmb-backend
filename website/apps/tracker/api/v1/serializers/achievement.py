from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from taggit.models import Tag
from taggit.serializers import TaggitSerializer, TagListSerializerField

from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    CareerEvent,
)


class AchievementSerializer(TaggitSerializer, serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    tags = TagListSerializerField()
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    career_event = serializers.PrimaryKeyRelatedField(
        required=False,
        allow_null=True,
        queryset=CareerEvent.objects.all(),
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
            "status",
            "status_label",
            "type",
            "type_label",
            "other_type_name",
            "tags",
            "completion_date",
            "career_event",
            "order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["order"]


class AchievementStatsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    completed = serializers.IntegerField()
    in_progress = serializers.IntegerField()
    draft = serializers.IntegerField()


class AchievementTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["slug", "name"]


class AchievementReorderSerializer(serializers.Serializer):
    ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Achievement.objects.all(),
        allow_empty=False,
    )


class AchievementBatchUpdateItemSerializer(AchievementSerializer):
    id = serializers.IntegerField()

    class Meta(AchievementSerializer.Meta):
        fields = [
            "id",
            "name",
            "description",
            "status",
            "type",
            "other_type_name",
            "tags",
            "completion_date",
            "career_event",
        ]
        read_only_fields = []


class AchievementBatchSerializer(serializers.Serializer):
    update = AchievementBatchUpdateItemSerializer(
        many=True, required=False, default=list
    )
    delete = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
    )

    def __init__(self, *args, **kwargs):
        kwargs["partial"] = True
        super().__init__(*args, **kwargs)


class AchievementBatchResultSerializer(serializers.Serializer):
    updated = AchievementSerializer(many=True)
    deleted = serializers.IntegerField()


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
        fields = [
            "id",
            "achievement",
            "name",
            "document",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "achievement",
            "document_text",
        ]


class UpdateAchievementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementDocument
        fields = [
            "name",
        ]
