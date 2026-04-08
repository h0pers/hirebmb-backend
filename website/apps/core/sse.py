import json

from django.http import StreamingHttpResponse
from rest_framework.renderers import BaseRenderer


def sse_chunk(delta: str) -> dict:
    """Incremental token from the model. Yields event type 'chunk' with the delta text."""
    return {"event": "chunk", "delta": delta}


def sse_meta(**kwargs) -> dict:
    """Stream metadata sent before the first chunk, e.g. conversation_id."""
    return {"event": "meta", **kwargs}


def sse_error(detail: str) -> dict:
    """Unrecoverable error that terminates the stream."""
    return {"event": "error", "detail": detail}


def sse_done() -> dict:
    """The Final event signaling the stream is complete."""
    return {"event": "done"}


class ServerSentEventResponse(StreamingHttpResponse):
    """
    A StreamingHttpResponse subclass for Server-Sent Events.

    Accepts an async generator that yields dicts. Each dict is serialized
    as a data: line. An optional 'event' key sets the SSE event type and
    is popped before serializing the payload.

    Usage:

        async def stream():
            yield sse_chunk("Hello")
            yield sse_done()

        return ServerSentEventResponse(stream())
    """

    def __init__(self, streaming_content, **kwargs):
        super().__init__(
            self._encode(streaming_content),
            content_type="text/event-stream",
            **kwargs,
        )
        self["Cache-Control"] = "no-cache"
        self["X-Accel-Buffering"] = "no"

    @staticmethod
    async def _encode(source):
        async for payload in source:
            event = payload.pop("event", None)
            if event:
                yield f"event: {event}\n"
            yield f"data: {json.dumps(payload)}\n\n"


class ServerSentEventRenderer(BaseRenderer):
    """Tells DRF this view accepts text/event-stream, passing content negotiation."""

    media_type = "text/event-stream"
    format = "event-stream"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data
