import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel


class AnalyticsReport(TimestampModel):
    class Status(models.TextChoices):
        COMPLETED = "completed", _("Completed")
        PROCESSING = "processing", _("Processing")
        CREATED = "created", _("Created")

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tracker_analytics_reports",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
    )
    file = models.FileField(
        null=True,
    )
    complete_time = models.DateTimeField(
        null=True,
        editable=False,
    )
