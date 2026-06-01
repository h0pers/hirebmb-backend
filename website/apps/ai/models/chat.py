import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel


class Chat(TimestampModel):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_chats",
    )
    title = models.CharField(
        max_length=255,
        blank=True,
    )
    # Points to the current branch tip; walking parent links gives the active history.
    active_leaf = models.ForeignKey(
        "Message",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_leaf_chats",
    )


class Message(TimestampModel):
    class Role(models.TextChoices):
        USER = "user", _("User")
        ASSISTANT = "assistant", _("Assistant")

    chat = models.ForeignKey(
        Chat,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
    )
    content = models.TextField()
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)

    class Meta(TimestampModel.Meta):
        ordering = ["created_at"]

    @property
    def branch_point_id(self) -> int:
        """Returns the user message ID to branch a new reply from."""
        return self.parent_id if self.role == Message.Role.ASSISTANT else self.pk

    def __str__(self):
        return f"{self.role}: {self.content[:60]}"
