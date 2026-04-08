import uuid

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel


def report_pdf_upload_to(instance, filename):
    return f"users/{instance.user_id}/reports/{filename}"


class Report(TimestampModel):
    class Status(models.TextChoices):
        GENERATING = "generating", _("Generating")
        READY = "ready", _("Ready")
        FAILED = "failed", _("Failed")

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    title = models.CharField(max_length=255)
    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.GENERATING,
    )
    snapshot = models.JSONField(
        encoder=DjangoJSONEncoder,
        null=True,
        blank=True,
        help_text=_(
            "Denormalized report data captured at generation time. "
            "Contains summary stats, career events with achievements, "
            "unassigned achievements, and monthly completion timeline."
        ),
    )
    pdf_file = models.FileField(
        upload_to=report_pdf_upload_to,
        null=True,
        blank=True,
        editable=False,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )

    class Meta(TimestampModel.Meta):
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.period_start} - {self.period_end})"

    @property
    def is_ready(self) -> bool:
        return self.status == self.Status.READY
