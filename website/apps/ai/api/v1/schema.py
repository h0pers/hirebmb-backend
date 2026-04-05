from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import serializers, status

from .serializers import (
    PromotionChatSerializer,
    PromotionGenerateSerializer,
    PromotionRewriteSerializer,
)

_TAGS = ["AI"]

_SSE_FORMAT = (
    "Server-Sent Events stream (`text/event-stream`). "
    "Each message follows the SSE wire format:\n\n"
    "```\n"
    "event: <type>\n"
    "data: {...}\n\n"
    "```\n\n"
)

_sse_stream = OpenApiResponse(
    description=(
        f"{_SSE_FORMAT}"
        "Event types:\n"
        '- `chunk` — incremental token: `{"delta": "..."}` \n'
        "- `done` — stream finished: `{}` \n"
        '- `error` — unrecoverable error: `{"detail": "..."}` \n'
    ),
    response=inline_serializer(
        "SSEStream",
        fields={"delta": serializers.CharField(required=False)},
    ),
)

_sse_chat_stream = OpenApiResponse(
    description=(
        f"{_SSE_FORMAT}"
        "Event types:\n"
        '- `meta` — sent first: `{"conversation_id": "<uuid>"}` \n'
        '- `chunk` — incremental token: `{"delta": "..."}` \n'
        "- `done` — stream finished: `{}` \n"
        '- `error` — unrecoverable error: `{"detail": "..."}` \n'
    ),
    response=inline_serializer(
        "SSEChatStream",
        fields={
            "conversation_id": serializers.UUIDField(required=False),
            "delta": serializers.CharField(required=False),
        },
    ),
)

promotion_generate_schema = extend_schema_view(
    post=extend_schema(
        summary="Generate promotion document",
        description=(
            "Generates a promotion document or self-review narrative from the user's "
            "achievements. Streams the result token-by-token via Server-Sent Events."
        ),
        tags=_TAGS,
        request=PromotionGenerateSerializer,
        responses={
            status.HTTP_200_OK: _sse_stream,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(description="Invalid input"),
        },
    )
)

promotion_rewrite_schema = extend_schema_view(
    post=extend_schema(
        summary="Rewrite text with AI",
        description=(
            "Rewrites or improves a piece of text using AI. "
            "An optional instruction controls the rewrite style. "
            "Streams the result token-by-token via Server-Sent Events."
        ),
        tags=_TAGS,
        request=PromotionRewriteSerializer,
        responses={
            status.HTTP_200_OK: _sse_stream,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(description="Invalid input"),
        },
    )
)

promotion_chat_schema = extend_schema_view(
    post=extend_schema(
        summary="Chat with AI promotion assistant",
        description=(
            "Chat-style endpoint for iteratively drafting and refining promotion content. "
            "Pass `conversation_id` from a previous response to continue an existing conversation. "
            "Streams the reply token-by-token via Server-Sent Events."
        ),
        tags=_TAGS,
        request=PromotionChatSerializer,
        responses={
            status.HTTP_200_OK: _sse_chat_stream,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(description="Invalid input"),
        },
    )
)
