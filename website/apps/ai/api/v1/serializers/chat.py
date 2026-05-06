from adrf.serializers import ModelSerializer, Serializer
from rest_framework import serializers

from apps.ai.models import Chat, Message
from apps.ai.services import AIService


class MessageSerializer(ModelSerializer):
    class Meta:
        model = Message
        fields = [
            "id",
            "role",
            "content",
            "parent_id",
            "created_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["sibling_ids"] = getattr(instance, "sibling_ids", [])
        data["sibling_index"] = getattr(instance, "sibling_index", None)
        return data


class ChatSerializer(ModelSerializer):
    class Meta:
        model = Chat
        fields = [
            "id",
            "title",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]


class ChatDetailSerializer(ModelSerializer):
    messages = serializers.SerializerMethodField()

    def get_messages(self, chat):
        if not chat.active_leaf_id:
            return []
        rows = AIService.build_branch_messages(chat.active_leaf_id, chat.pk)
        return MessageSerializer(rows, many=True).data

    class Meta:
        model = Chat
        fields = [
            "id",
            "title",
            "messages",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]


class SendMessageSerializer(Serializer):
    message = serializers.CharField(max_length=10_000)


class EditMessageSerializer(Serializer):
    content = serializers.CharField(max_length=10_000)
