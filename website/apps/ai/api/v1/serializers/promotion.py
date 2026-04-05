from rest_framework import serializers


class PromotionGenerateSerializer(serializers.Serializer):
    """Input for generating a promotion document from user's achievements."""

    tone = serializers.ChoiceField(
        choices=["professional", "casual", "executive"],
        default="professional",
    )
    achievement_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="Specific achievement IDs to include. If empty, uses all.",
    )


class PromotionRewriteSerializer(serializers.Serializer):
    """Input for rewriting/improving a piece of text."""

    text = serializers.CharField()
    instruction = serializers.CharField(
        required=False,
        help_text="Optional instruction for how to rewrite, e.g. 'make it more concise'.",
    )


class PromotionChatSerializer(serializers.Serializer):
    """Input for a chat-style interaction to iterate on promotion content."""

    message = serializers.CharField()
    conversation_id = serializers.UUIDField(
        required=False,
        help_text="ID of an existing conversation to continue.",
    )


class PromotionChatResponseSerializer(serializers.Serializer):
    """Response from the AI chat endpoint."""

    conversation_id = serializers.UUIDField()
    message = serializers.CharField()


class PromotionGenerateResponseSerializer(serializers.Serializer):
    """Response from the AI generate endpoint."""

    content = serializers.CharField()
