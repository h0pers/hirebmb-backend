import uuid

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import F
from django.utils.translation import gettext_lazy as _
from taggit.managers import TaggableManager

from apps.core.models import DescriptiveModel, TimestampModel

# Create your models here.


def document_upload_path(instance: "AchievementDocument", filename: str) -> str:
    return f"achievements/{instance.achievement_id}/documents/{filename}"


class Achievement(DescriptiveModel, TimestampModel):
    class Status(models.TextChoices):
        DRAFT = "draft"
        IN_PROGRESS = "in_progress"
        COMPLETED = "completed"

    class Type(models.TextChoices):
        SKILL = "skill", _("Skill")
        PROJECT = "project", _("Project")
        CERTIFICATION = "cert", _("Certification")
        EVENT = "event", _("Community & Events")
        MILESTONE = "milestone", _("Milestone")
        OTHER = "other", _("Other")

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
    )
    other_type_name = models.CharField(
        max_length=20,
        blank=True,
    )
    tags = TaggableManager()
    completion_date = models.DateField(
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tracker_achievements",
    )

    class Meta(DescriptiveModel.Meta, TimestampModel.Meta):
        ordering = [
            F("completion_date").desc(nulls_last=True),
            "-created_at",
        ]
        indexes = [
            *DescriptiveModel.Meta.indexes,
            GinIndex(
                name="%(class)s_otn_trgm_gin",
                fields=["other_type_name"],
                opclasses=["gin_trgm_ops"],
            ),
        ]

    def clean(self):
        super().clean()

        if self.other_type_name and self.type != self.Type.OTHER:
            raise ValidationError(
                {
                    "other_type_name": _(
                        "Other type name is allowed only for 'Other' type"
                    ),
                }
            )

        if self.is_completed is not bool(self.completion_date):
            if self.is_completed:
                raise ValidationError(
                    {"completion_date": _("Completion date is required")}
                )
            else:
                raise ValidationError(
                    {
                        "completion_date": _(
                            "Completion date can be set only if completed"
                        )
                    }
                )

    @property
    def is_completed(self) -> bool:
        return self.status == self.Status.COMPLETED

    @property
    def in_progress(self) -> bool:
        return self.status == self.Status.IN_PROGRESS

    @property
    def is_draft(self) -> bool:
        return self.status == self.Status.DRAFT


class AchievementDocument(TimestampModel):
    name = models.CharField(
        max_length=255,
    )
    achievement = models.ForeignKey(
        Achievement,
        on_delete=models.CASCADE,
        related_name="proofs",
    )
    document = models.FileField(
        upload_to=document_upload_path,
        validators=[FileExtensionValidator(["pdf", "docx", "txt"])],
    )
    document_text = models.TextField(
        blank=True,
        editable=False,
    )


class AchievementLink(TimestampModel):
    name = models.CharField(
        max_length=255,
    )
    achievement = models.ForeignKey(
        Achievement,
        on_delete=models.CASCADE,
        related_name="links",
    )
    link = models.URLField()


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
