from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.tracker.models import CareerEvent

User = get_user_model()


class CareerEventSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    is_current = serializers.BooleanField(read_only=True)
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    def validate(self, attrs):
        instance = self.instance

        start_date = attrs.get("start_date", getattr(instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(instance, "end_date", None))

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": _("End date must be after start date")}
            )

        return attrs

    class Meta:
        model = CareerEvent
        fields = [
            "id",
            "user",
            "title",
            "organization",
            "type",
            "type_label",
            "start_date",
            "end_date",
            "is_current",
            "created_at",
            "updated_at",
        ]


class AdminCareerEventSerializer(CareerEventSerializer):
    user = serializers.PrimaryKeyRelatedField(
        required=False,
        default=serializers.CurrentUserDefault(),
        queryset=User.objects.all(),
    )


class CareerEventInlineSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    is_current = serializers.BooleanField(read_only=True)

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
        ]
