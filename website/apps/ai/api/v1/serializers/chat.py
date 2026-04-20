from rest_framework import serializers

from apps.ai.models import Chat, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = [
            "id",
            "role",
            "content",
            "created_at",
        ]


class ChatSerializer(serializers.ModelSerializer):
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


class ChatDetailSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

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


class SendMessageSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=10_000)
