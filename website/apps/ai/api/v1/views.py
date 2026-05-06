import logging
import uuid

import posthog
import sentry_sdk
from adrf import mixins
from adrf.generics import GenericAPIView
from adrf.views import APIView
from adrf.viewsets import GenericViewSet
from anthropic import APIError as AnthropicAPIError
from django.shortcuts import aget_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.ai.models import Chat, Message
from apps.ai.services import AIService, ContextService
from apps.ai.services import StreamReplyResult as AiStreamResult
from apps.core.sse import (
    ServerSentEventResponse,
    sse_chunk,
    sse_done,
    sse_error,
    sse_meta,
)
from apps.payments.api.v1.permissions import CanUseAI

from .schema import (
    chat_viewset_schema,
    message_activate_schema,
    message_edit_schema,
    message_retry_schema,
)
from .serializers import (
    ChatDetailSerializer,
    ChatSerializer,
    EditMessageSerializer,
    SendMessageSerializer,
)
from .throttles import AiMessageThrottle

logger = logging.getLogger(__name__)


async def _get_chat_and_message(
    chat_pk: uuid.UUID, message_pk: int, user
) -> tuple[Chat, Message]:
    chat = await aget_object_or_404(Chat, pk=chat_pk, user=user)
    message = await aget_object_or_404(Message, pk=message_pk, chat=chat)
    return chat, message


def _sse_stream(
    chat: Chat, system_prompt: str, message_id: int = None, user_message_id: int = None
) -> ServerSentEventResponse:
    async def stream():
        if user_message_id is not None:
            yield sse_meta(message_id=user_message_id)
        result = AiStreamResult()
        try:
            service = AIService()
            async for delta in service.stream_reply(
                system_prompt, chat, message_id=message_id, result=result
            ):
                yield sse_chunk(delta)
        except AnthropicAPIError as e:
            logger.error("Anthropic API error in chat %s", chat.pk, exc_info=e)
            sentry_sdk.capture_exception(e)
            yield sse_error(
                "We are facing some issues on our side. Please try again later."
            )
        else:
            if result.message is not None:
                yield sse_meta(assistant_message_id=result.message.pk)
        yield sse_done()

    return ServerSentEventResponse(stream())


@chat_viewset_schema
class ChatViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    def get_permissions(self):
        if self.action in ("acreate", "message"):
            return [IsAuthenticated(), CanUseAI()]
        return [IsAuthenticated()]

    def get_throttles(self):
        if self.action == "message":
            return [AiMessageThrottle()]
        return []

    def get_queryset(self):
        return Chat.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "aretrieve":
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

        msg = await AIService.record_user_turn(chat, user_message)
        system_prompt = await ContextService.build_system_prompt(request.user)
        return _sse_stream(chat, system_prompt, user_message_id=msg.pk if msg else None)


@message_retry_schema
class MessageRetryView(APIView):
    permission_classes = [IsAuthenticated, CanUseAI]
    throttle_classes = [AiMessageThrottle]

    async def post(self, request, chat_pk, message_pk):
        chat, message = await _get_chat_and_message(chat_pk, message_pk, request.user)
        posthog.capture("ai_message_retried", distinct_id=str(request.user.pk))
        system_prompt = await ContextService.build_system_prompt(request.user)
        return _sse_stream(chat, system_prompt, message_id=message.pk)


@message_edit_schema
class MessageEditView(GenericAPIView):
    permission_classes = [IsAuthenticated, CanUseAI]
    throttle_classes = [AiMessageThrottle]
    serializer_class = EditMessageSerializer

    async def post(self, request, chat_pk, message_pk):
        chat, message = await _get_chat_and_message(chat_pk, message_pk, request.user)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        content = serializer.validated_data["content"]

        posthog.capture("ai_message_edited", distinct_id=str(request.user.pk))
        msg = await AIService.record_edit_turn(chat, content, message)
        system_prompt = await ContextService.build_system_prompt(request.user)
        return _sse_stream(chat, system_prompt, user_message_id=msg.pk)


@message_activate_schema
class MessageActivateView(APIView):
    permission_classes = [IsAuthenticated]

    async def post(self, request, chat_pk, message_pk):
        chat, message = await _get_chat_and_message(chat_pk, message_pk, request.user)
        await AIService.activate_branch(chat, message.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
