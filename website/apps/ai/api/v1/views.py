import posthog
from adrf import mixins
from adrf.viewsets import GenericViewSet
from anthropic import APIError as AnthropicAPIError
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.ai.models import Chat
from apps.ai.services.ai_service import AIService
from apps.ai.services.context_service import ContextService
from apps.core.sse import ServerSentEventResponse, sse_chunk, sse_done, sse_error
from apps.payments.api.v1.permissions import CanUseAI

from .schema import chat_viewset_schema
from .serializers import ChatDetailSerializer, ChatSerializer, SendMessageSerializer


@chat_viewset_schema
class ChatViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    def get_permissions(self):
        if self.action in ("create", "message"):
            return [IsAuthenticated(), CanUseAI()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return Chat.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ChatDetailSerializer
        if self.action == "message":
            return SendMessageSerializer
        return ChatSerializer

    async def perform_acreate(self, serializer):
        await serializer.asave(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="message")
    async def message(self, request, **kwargs):
        chat = await self.aget_object()

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_message = serializer.validated_data["message"]
        posthog.capture("ai_message_sent", distinct_id=str(request.user.pk))

        if not chat.title:
            chat.title = user_message[:60]
            await chat.asave(update_fields=["title", "updated_at"])

        system_prompt = await ContextService.build_system_prompt(request.user)

        async def stream():
            try:
                service = AIService()
                async for delta in service.chat(system_prompt, chat, user_message):
                    yield sse_chunk(delta)
            except AnthropicAPIError:
                yield sse_error("AI service error. Please try again.")
            yield sse_done()

        return ServerSentEventResponse(stream())
