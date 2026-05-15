from datetime import date

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel


class CareerEventQuerySet(models.QuerySet):
    def current(self):
        return self.filter(end_date__isnull=True)

    def past(self):
        return self.filter(end_date__isnull=False)

    def overlapping(self, period_start: date, period_end: date):
        """
        Events overlapping [period_start, period_end].

        Rules:
        - both NULL -> always included
        - start_date NULL -> point event at end_date
        - end_date NULL -> ongoing event
        """
        return self.filter(
            # both dates missing
            Q(start_date__isnull=True, end_date__isnull=True)
            |
            # overlap logic
            (
                (
                    Q(start_date__lte=period_end)
                    | Q(start_date__isnull=True, end_date__lte=period_end)
                )
                & (Q(end_date__isnull=True) | Q(end_date__gte=period_start))
            )
        )


CareerEventManager = models.Manager.from_queryset(CareerEventQuerySet)


class CareerEvent(TimestampModel):
    class Type(models.TextChoices):
        JOB = "job", _("Job")
        EDUCATION = "education", _("Education")
        FREELANCE = "freelance", _("Freelance")
        VOLUNTEER = "volunteer", _("Volunteer")
        OTHER = "other", _("Other")

    objects = CareerEventManager()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="career_events",
    )
    title = models.CharField(
        max_length=255,
        help_text=_("Role or position title"),
    )
    organization = models.CharField(
        max_length=255,
        blank=True,
        help_text=_("Company, institution, or organization name"),
    )
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.JOB,
    )
    start_date = models.DateField(
        null=True,
        blank=True,
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text=_("Leave blank if currently ongoing"),
    )

    class Meta(TimestampModel.Meta):
        ordering = [models.F("start_date").desc(nulls_last=True)]

    def __str__(self) -> str:
        org = f" @ {self.organization}" if self.organization else ""
        return f"{self.title}{org}"

    @property
    def is_current(self) -> bool:
        return self.end_date is None
