from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel
from apps.payments.registry import QuotaRegistry


class UsageCounter(TimestampModel):
    """
    Per-user consumption counter for a metric within a billing period.

    `period_start` is the first day of the user's current billing period
    (subscription start or calendar month for free users).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="usage_counters",
    )
    metric = models.CharField(max_length=64, choices=QuotaRegistry.choices)
    period_start = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)

    class Meta(TimestampModel.Meta):
        constraints = [
            models.UniqueConstraint(
                fields=["user", "metric", "period_start"],
                name="unique_user_metric_period",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "metric", "period_start"]),
        ]

    def __str__(self) -> str:
        """E.g. ``alice@example.com - reports - 2026-05-01 00:00 UTC = 3``."""
        return f"{self.user} - {self.metric} - {self.period_start:%Y-%m-%d %H:%M %Z} = {self.count}"


class UserQuotaReset(TimestampModel):
    """Per-user, per-metric override of the quota cycle anchor."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quota_resets",
    )
    metric = models.CharField(max_length=64, choices=QuotaRegistry.choices)
    next_reset_at = models.DateTimeField(
        help_text=_(
            "Anchor datetime for this user's quota cycle. Acts as the next "
            "reset moment; subsequent resets align to this datetime plus the "
            "metric's period. Has no effect on TOTAL-period metrics."
        ),
    )

    class Meta(TimestampModel.Meta):
        constraints = [
            models.UniqueConstraint(
                fields=["user", "metric"],
                name="unique_user_quota_reset",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "metric"]),
        ]

    def __str__(self) -> str:
        return f"{self.user} - {self.metric} -> {self.next_reset_at:%Y-%m-%d %H:%M %Z}"
