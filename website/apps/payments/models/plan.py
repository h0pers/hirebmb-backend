from datetime import datetime

from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from ordered_model.models import OrderedModel, OrderedModelManager, OrderedModelQuerySet

from apps.core.models import ActivatableModel, DescriptiveModel, TimestampModel
from apps.payments.registry import QuotaRegistry


class QuotaLimit(TimestampModel):
    """Abstract base for a quota cap row (metric + period + limit)."""

    class Period(models.TextChoices):
        HOUR = "hour", _("Hour")
        DAY = "day", _("Day")
        WEEK = "week", _("Week")
        MONTH = "month", _("Month")
        YEAR = "year", _("Year")
        TOTAL = "total", _("Total")

    FIXED_COUNT_PERIODS = (Period.TOTAL,)

    metric = models.CharField(max_length=64, choices=QuotaRegistry.choices)
    period = models.CharField(
        max_length=16,
        choices=Period.choices,
        default=Period.MONTH,
    )
    period_count = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text=_("Multiplier on `period`. Must be 1 for TOTAL."),
    )
    limit = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text=_(
            "Omit the row for unlimited. To block a metric entirely, "
            "remove the corresponding Permission from the Plan."
        ),
    )

    class Meta(TimestampModel.Meta):
        abstract = True

    def clean(self) -> None:
        super().clean()
        if self.period in self.FIXED_COUNT_PERIODS and self.period_count != 1:
            raise ValidationError({"period_count": _("Period count must be 1.")})


class PlanQuerySet(OrderedModelQuerySet):
    def published(self):
        return self.filter(
            is_active=True,
            is_public=True,
        )


class PlanManager(OrderedModelManager.from_queryset(PlanQuerySet)):
    pass


class PublishedPlanManager(PlanManager):
    def get_queryset(self):
        return super().get_queryset().published()


class Plan(OrderedModel, ActivatableModel, DescriptiveModel, TimestampModel):
    """Access tier (e.g. Free, Pro). Owns quota limits and feature permissions."""

    slug = models.SlugField(unique=True)
    is_default_free = models.BooleanField(
        default=False,
        verbose_name=_("Default free plan"),
    )
    # Used for Global/Internal plans e.g. (Unlimited plan for administrators' usage only)
    is_public = models.BooleanField(
        default=True,
        verbose_name=_("Public"),
    )
    permissions = models.ManyToManyField(
        Permission,
        related_name="plans",
        blank=True,
    )

    objects = PlanManager()
    published_objects = PublishedPlanManager()

    class Meta(
        OrderedModel.Meta,
        ActivatableModel.Meta,
        DescriptiveModel.Meta,
        TimestampModel.Meta,
    ):
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_default_free"],
                condition=models.Q(is_default_free=True),
                name="unique_default_free_plan",
                violation_error_message=_(
                    "Only one plan can be marked as the default free plan."
                ),
            ),
        ]


class PlanLimit(QuotaLimit):
    """Per-Plan quota cap for a metric over a period. Absent row = unlimited, 0 = blocked."""

    plan = models.ForeignKey(
        Plan,
        on_delete=models.CASCADE,
        related_name="limits",
    )

    class Meta(QuotaLimit.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["plan", "metric"],
                name="unique_plan_metric",
            ),
        ]

    def __str__(self) -> str:
        unit = (
            f"{self.period_count} {self.period}"
            if self.period_count != 1
            else self.period
        )
        return f"{self.plan} - {self.metric}/{unit} = {self.limit}"


class UserPlanLimitOverrideQuerySet(models.QuerySet):
    def active(self, now: datetime | None = None):
        now = now or timezone.now()
        return self.filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now)
        )


class UserPlanLimitOverrideManager(
    models.Manager.from_queryset(UserPlanLimitOverrideQuerySet)
):
    pass


class UserPlanLimitOverride(QuotaLimit):
    """Per-user quota cap override. Wins over PlanLimit while active."""

    limit = models.PositiveIntegerField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="limit_overrides",
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    objects = UserPlanLimitOverrideManager()

    class Meta(QuotaLimit.Meta):
        abstract = False
        constraints = [
            models.UniqueConstraint(
                fields=["user", "metric"],
                name="unique_user_metric_override",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "metric"]),
        ]

    def __str__(self) -> str:
        unit = (
            f"{self.period_count} {self.period}"
            if self.period_count != 1
            else self.period
        )
        suffix = (
            f" until {self.expires_at:%Y-%m-%d %H:%M %Z}" if self.expires_at else ""
        )
        return f"{self.user} - {self.metric}/{unit} = {self.limit}{suffix}"
