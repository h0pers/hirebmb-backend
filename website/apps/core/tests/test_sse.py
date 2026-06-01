import asyncio

from apps.core.sse import (
    ServerSentEventRenderer,
    ServerSentEventResponse,
    sse_chunk,
    sse_done,
    sse_error,
    sse_meta,
)


def test_sse_chunk_shape():
    assert sse_chunk("hello") == {"event": "chunk", "delta": "hello"}


def test_sse_meta_shape():
    assert sse_meta(conversation_id=7, model="claude") == {
        "event": "meta",
        "conversation_id": 7,
        "model": "claude",
    }


def test_sse_meta_no_kwargs():
    assert sse_meta() == {"event": "meta"}


def test_sse_error_shape():
    assert sse_error("boom") == {"event": "error", "detail": "boom"}


def test_sse_done_shape():
    assert sse_done() == {"event": "done"}


async def _stream():
    yield sse_meta(conversation_id=1)
    yield sse_chunk("Hi")
    yield sse_done()


async def _collect(resp):
    out = []
    async for chunk in resp.streaming_content:
        out.append(chunk if isinstance(chunk, str) else chunk.decode())
    return out


class TestServerSentEventResponse:
    def test_headers_set_for_sse(self):
        resp = ServerSentEventResponse(_stream())
        assert resp["Content-Type"].startswith("text/event-stream")
        assert resp["Cache-Control"] == "no-cache"
        assert resp["X-Accel-Buffering"] == "no"

    def test_events_serialized_with_event_and_data_lines(self):
        resp = ServerSentEventResponse(_stream())
        chunks = asyncio.run(_collect(resp))
        joined = "".join(chunks)
        assert "event: meta\n" in joined
        assert 'data: {"conversation_id": 1}\n\n' in joined
        assert "event: chunk\n" in joined
        assert 'data: {"delta": "Hi"}\n\n' in joined
        assert "event: done\n" in joined
        assert "data: {}\n\n" in joined

    def test_event_key_popped_from_data(self):
        resp = ServerSentEventResponse(_stream())
        chunks = asyncio.run(_collect(resp))
        joined = "".join(chunks)
        assert '"event":' not in joined


class TestServerSentEventRenderer:
    def test_media_type(self):
        assert ServerSentEventRenderer.media_type == "text/event-stream"

    def test_format(self):
        assert ServerSentEventRenderer.format == "event-stream"

    def test_render_passes_data_through(self):
        renderer = ServerSentEventRenderer()
        sentinel = object()
        assert renderer.render(sentinel) is sentinel
