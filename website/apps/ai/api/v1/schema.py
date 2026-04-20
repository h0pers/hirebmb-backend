from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import serializers, status

from .serializers import ChatDetailSerializer, ChatSerializer, SendMessageSerializer

_TAGS = ["AI"]

_SSE_FORMAT = (
    "Server-Sent Events stream (`text/event-stream`). "
    "Each message follows the SSE wire format:\n\n"
    "```\n"
    "event: <type>\n"
    "data: {...}\n\n"
    "```\n\n"
)

_sse_chat_stream = OpenApiResponse(
    description=(
        f"{_SSE_FORMAT}"
        "Event types:\n"
        '- `chunk` — incremental token: `{"delta": "..."}` \n'
        "- `done` — stream finished: `{}` \n"
        '- `error` — unrecoverable error: `{"detail": "..."}` \n'
    ),
    response=inline_serializer(
        "SSEChatStream",
        fields={
            "delta": serializers.CharField(required=False),
        },
    ),
)

chat_viewset_schema = extend_schema_view(
    list=extend_schema(
        summary="List chats",
        tags=_TAGS,
        responses={status.HTTP_200_OK: ChatSerializer(many=True)},
    ),
    create=extend_schema(
        summary="Create chat",
        tags=_TAGS,
        responses={status.HTTP_201_CREATED: ChatSerializer},
    ),
    retrieve=extend_schema(
        summary="Get chat with messages",
        tags=_TAGS,
        responses={status.HTTP_200_OK: ChatDetailSerializer},
    ),
    destroy=extend_schema(
        summary="Delete chat",
        tags=_TAGS,
        responses={status.HTTP_204_NO_CONTENT: None},
    ),
    message=extend_schema(
        summary="Send message",
        description=(
            "Send a message to the chat and stream the AI reply token-by-token via SSE."
        ),
        tags=_TAGS,
        request=SendMessageSerializer,
        responses={status.HTTP_200_OK: _sse_chat_stream},
    ),
)
