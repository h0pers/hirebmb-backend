from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Literal

from anthropic.types import MessageParam
from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models.query import RawQuerySet

from apps.ai.client import get_async_client, get_model
from apps.ai.models import Chat, Message

HISTORY_TURN_LIMIT: int = 20

# Walks from the given leaf up to the root via parent links, returns branch in
# chronological order. Single round-trip regardless of branch depth.
_BRANCH_HISTORY_SQL = """
WITH RECURSIVE branch(id, role, content, parent_id, created_at) AS (
    SELECT id, role, content, parent_id, created_at
    FROM ai_message
    WHERE id = %s
    UNION ALL
    SELECT m.id, m.role, m.content, m.parent_id, m.created_at
    FROM ai_message m
    INNER JOIN branch b ON m.id = b.parent_id
)
SELECT id, role, content, parent_id, created_at FROM branch ORDER BY created_at
"""

# Walks the branch once and attaches every sibling group via array_agg — one round-trip
# for both the message history and the branch-navigation data.
_BRANCH_WITH_SIBLINGS_SQL = """
WITH RECURSIVE branch(id, role, content, parent_id, created_at) AS (
    SELECT id, role, content, parent_id, created_at
    FROM ai_message
    WHERE id = %s
    UNION ALL
    SELECT m.id, m.role, m.content, m.parent_id, m.created_at
    FROM ai_message m
    INNER JOIN branch b ON m.id = b.parent_id
),
siblings AS (
    SELECT sib.id, sib.parent_id, sib.created_at
    FROM ai_message sib
    WHERE sib.chat_id = %s
      AND (
        sib.parent_id IN (SELECT parent_id FROM branch WHERE parent_id IS NOT NULL)
        OR (sib.parent_id IS NULL AND EXISTS (SELECT 1 FROM branch WHERE parent_id IS NULL))
      )
)
SELECT
    b.id,
    b.role,
    b.content,
    b.parent_id,
    b.created_at,
    array_agg(s.id ORDER BY s.created_at)                            AS sibling_ids,
    array_position(array_agg(s.id ORDER BY s.created_at), b.id) - 1 AS sibling_index
FROM branch b
JOIN siblings s ON s.parent_id IS NOT DISTINCT FROM b.parent_id
GROUP BY b.id, b.role, b.content, b.parent_id, b.created_at
ORDER BY b.created_at
"""

# Walks down from the given message to the most recently created leaf in its subtree.
# Uses NOT EXISTS (correlated index lookup per node) instead of NOT IN (full table scan).
_SUBTREE_LATEST_LEAF_SQL = """
WITH RECURSIVE subtree(id) AS (
    SELECT id FROM ai_message WHERE id = %s
    UNION ALL
    SELECT m.id FROM ai_message m
    INNER JOIN subtree s ON m.parent_id = s.id
)
SELECT id FROM subtree
WHERE NOT EXISTS (SELECT 1 FROM ai_message WHERE parent_id = subtree.id)
ORDER BY id DESC
LIMIT 1
"""


@dataclass
class StreamReplyResult:
    message: "Message | None" = field(default=None, init=False)


@dataclass
class MessageDTO:
    role: Literal["user", "assistant"]
    content: str


@dataclass
class HistoryDTO:
    messages: list[MessageDTO]

    def to_api_format(self) -> list[MessageParam]:
        return [
            MessageParam(role=msg.role, content=msg.content) for msg in self.messages
        ]


class AIService:
    """
    Wraps the Anthropic SDK. All methods are async generators that yield
    text delta strings suitable for SSE streaming.
    """

    def __init__(self):
        self._client = get_async_client()
        self._model = get_model()

    @staticmethod
    def fetch_branch(leaf_id: int) -> RawQuerySet:
        """Returns a lazy RawQuerySet for the active branch. Caller is responsible for evaluation."""
        return Message.objects.raw(_BRANCH_HISTORY_SQL, [leaf_id])

    @staticmethod
    def build_branch_messages(leaf_id: int, chat_id) -> RawQuerySet:
        """Returns the active branch with sibling_ids attached via array_agg. Caller evaluates."""
        return Message.objects.raw(_BRANCH_WITH_SIBLINGS_SQL, [leaf_id, chat_id])

    @staticmethod
    def find_subtree_leaf(message_id: int) -> int:
        """Returns the most recently created leaf ID in the subtree rooted at message_id."""
        rows = list(Message.objects.raw(_SUBTREE_LATEST_LEAF_SQL, [message_id]))
        return rows[0].id if rows else message_id

    @classmethod
    async def activate_branch(cls, chat: Chat, message_id: int) -> None:
        """Sets chat.active_leaf to the latest leaf in the subtree rooted at message_id."""
        leaf_id = await sync_to_async(cls.find_subtree_leaf)(message_id)
        chat.active_leaf_id = leaf_id
        await chat.asave(update_fields=["active_leaf", "updated_at"])

    @staticmethod
    async def has_unanswered_message(chat: Chat) -> bool:
        """Checks only the active-branch tip, not the latest row by timestamp."""
        if not chat.active_leaf_id:
            return False
        role = (
            await Message.objects.filter(id=chat.active_leaf_id)
            .values_list("role", flat=True)
            .afirst()
        )
        return role == Message.Role.USER

    @classmethod
    async def record_user_turn(cls, chat: Chat, user_message: str) -> Message | None:
        """
        Records the user's turn before streaming:
        - Sets the chat title from the first message if missing
        - Saves the user message unless it's a retry (unanswered message already in DB)
        - Returns the new Message, or None if it was a retry
        """
        if not chat.title:
            chat.title = user_message[:60]
            await chat.asave(update_fields=["title", "updated_at"])

        if not await cls.has_unanswered_message(chat):
            return await sync_to_async(cls._save_user_message)(
                chat, user_message, chat.active_leaf_id
            )

        return None

    @classmethod
    async def record_edit_turn(
        cls, chat: Chat, content: str, original: Message
    ) -> Message:
        """
        Creates a new user message as a sibling of original, branching from the same parent.
        After this call, chat.active_leaf points to the new user message, ready for stream_reply.
        Returns the new Message.
        """
        return await sync_to_async(cls._save_user_message)(
            chat, content, original.parent_id
        )

    @classmethod
    async def build_history(cls, chat: Chat, leaf_id: int = None) -> HistoryDTO:
        """
        Returns only the messages on the active branch via recursive CTE.
        Uses leaf_id when provided, otherwise falls back to chat.active_leaf_id.
        """
        effective_leaf_id = leaf_id or chat.active_leaf_id
        if not effective_leaf_id:
            return HistoryDTO(messages=[])

        rows = await sync_to_async(list)(cls.fetch_branch(effective_leaf_id))
        truncated = rows[-HISTORY_TURN_LIMIT:]
        while truncated and truncated[0].role != Message.Role.USER:
            truncated = truncated[1:]
        return HistoryDTO(
            messages=[MessageDTO(role=m.role, content=m.content) for m in truncated]
        )

    async def stream_reply(
        self,
        system_prompt: str,
        chat: Chat,
        message_id: int = None,
        result: StreamReplyResult = None,
    ) -> AsyncGenerator[str, None]:
        """
        Streams the AI reply and saves it as a new branch node.

        Normal flow (message_id=None): responds to the current active_leaf user message.
        Retry flow (message_id provided): branches from the given message — if it is an
        assistant message its parent user message is used, if it is a user message it is
        used directly.

        If result is provided, populates result.message with the saved assistant Message.
        """
        if message_id is not None:
            # Retry: resolve the user message to branch from via branch_point_id.
            try:
                msg = await Message.objects.only("role", "parent_id").aget(
                    id=message_id
                )
            except Message.DoesNotExist:
                raise
            user_message_id = msg.branch_point_id
        else:
            # Normal send / edit: active_leaf was just set to the user message.
            user_message_id = chat.active_leaf_id

        history = await self.build_history(chat, leaf_id=user_message_id)

        full_reply = []
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            messages=history.to_api_format(),
        ) as stream:
            async for delta in stream.text_stream:
                full_reply.append(delta)
                yield delta
            final_message = await stream.get_final_message()

        usage = final_message.usage
        assistant_msg = await sync_to_async(AIService._save_assistant_message)(
            chat,
            "".join(full_reply),
            user_message_id,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
        )
        if result is not None:
            result.message = assistant_msg

    @staticmethod
    @transaction.atomic
    def _save_user_message(chat: Chat, user_message: str, parent_id: int) -> Message:
        msg = Message.objects.create(
            chat=chat,
            role=Message.Role.USER,
            content=user_message,
            parent_id=parent_id,
        )
        chat.active_leaf = msg
        chat.save(update_fields=["active_leaf", "updated_at"])
        return msg

    @staticmethod
    @transaction.atomic
    def _save_assistant_message(
        chat: Chat,
        reply: str,
        parent_id: int,
        *,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> Message:
        msg = Message.objects.create(
            chat=chat,
            role=Message.Role.ASSISTANT,
            content=reply,
            parent_id=parent_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        chat.active_leaf = msg
        chat.save(update_fields=["active_leaf", "updated_at"])
        return msg
