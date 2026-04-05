from adrf.views import APIView
from rest_framework.permissions import IsAuthenticated

from apps.core.sse import ServerSentEventResponse, sse_chunk, sse_done, sse_meta

from .schema import (
    promotion_chat_schema,
    promotion_generate_schema,
    promotion_rewrite_schema,
)
from .serializers import (
    PromotionChatSerializer,
    PromotionGenerateSerializer,
    PromotionRewriteSerializer,
)


@promotion_generate_schema
class PromotionGenerateView(APIView):
    """Generate a promotion document / self-review from achievements via SSE."""

    permission_classes = [IsAuthenticated]

    async def post(self, request):
        serializer = PromotionGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        async def stream():
            # TODO: call AI service, yield token chunks
            yield sse_chunk("")
            yield sse_done()

        return ServerSentEventResponse(stream())


@promotion_rewrite_schema
class PromotionRewriteView(APIView):
    """Rewrite or improve a piece of text using AI via SSE."""

    permission_classes = [IsAuthenticated]

    async def post(self, request):
        serializer = PromotionRewriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        async def stream():
            # TODO: call AI service, yield token chunks
            yield sse_chunk("")
            yield sse_done()

        return ServerSentEventResponse(stream())


@promotion_chat_schema
class PromotionChatView(APIView):
    """Chat-style SSE endpoint for iterating on promotion content."""

    permission_classes = [IsAuthenticated]

    async def post(self, request):
        serializer = PromotionChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        async def stream():
            # TODO: call AI service, manage conversation history, yield token chunks
            yield sse_meta(conversation_id=None)
            yield sse_chunk("")
            yield sse_done()

        return ServerSentEventResponse(stream())
