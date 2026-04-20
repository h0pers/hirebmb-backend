from collections.abc import AsyncGenerator

import anthropic
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import transaction

from apps.ai.models import Chat, Message


class AIService:
    """
    Wraps the Anthropic SDK. All methods are async generators that yield
    text delta strings suitable for SSE streaming.
    """

    def __init__(self):
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._model = settings.ANTHROPIC_MODEL

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> AsyncGenerator[str, None]:
        """Stream a one-shot generation (no history)."""
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        ) as stream:
            async for delta in stream.text_stream:
                yield delta

    async def rewrite(
        self,
        system_prompt: str,
        text: str,
        instruction: str,
    ) -> AsyncGenerator[str, None]:
        """Stream a rewrite of the given text following the instruction."""
        content = (
            f"Rewrite the following text.\n\n"
            f"Instruction: {instruction}\n\n"
            f"Text:\n{text}"
        )
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": content}],
        ) as stream:
            async for delta in stream.text_stream:
                yield delta

    async def chat(
        self,
        system_prompt: str,
        chat: Chat,
        user_message: str,
    ) -> AsyncGenerator[str, None]:
        """
        Stream a chat reply. Loads full message history from the Chat,
        appends the new user message, streams the response, then saves
        both turns atomically to keep history consistent.
        """
        history = [
            {"role": msg.role, "content": msg.content}
            async for msg in chat.messages.all()
        ]
        history.append({"role": Message.Role.USER, "content": user_message})

        full_reply = []
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            messages=history,
        ) as stream:
            async for delta in stream.text_stream:
                full_reply.append(delta)
                yield delta

        # Persist both turns atomically - partial history would corrupt future context.
        # Transactions don't work in async mode (Django 5.2), so we use sync_to_async.
        await sync_to_async(self._save_messages)(
            chat,
            user_message,
            "".join(full_reply),
        )

    @staticmethod
    def _save_messages(chat: Chat, user_message: str, assistant_reply: str) -> None:
        with transaction.atomic():
            Message.objects.create(
                chat=chat,
                role=Message.Role.USER,
                content=user_message,
            )
            Message.objects.create(
                chat=chat,
                role=Message.Role.ASSISTANT,
                content=assistant_reply,
            )
