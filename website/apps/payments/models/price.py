from django.contrib.auth.models import Group
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel

from .product import Product


class Price(TimestampModel):
    """
    Pricing configuration for subscriptions
    """

    class BillingInterval(models.TextChoices):
        DAY = "day", _("Day")
        WEEK = "week", _("Week")
        MONTH = "month", _("Month")
        YEAR = "year", _("Year")

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="prices",
    )
    stripe_price_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text=_("Stripe price identifier"),
    )
    nickname = models.CharField(max_length=150, blank=True)

    currency = models.CharField(
        max_length=10,
        default="usd",
        help_text=_("ISO 4217 currency code"),
    )
    unit_amount = models.BigIntegerField(
        help_text=_("Amount in the smallest currency unit"),
    )

    recurring_interval = models.CharField(
        max_length=10,
        choices=BillingInterval.choices,
        blank=True,
        help_text=_("Billing interval for recurring prices"),
    )
    recurring_interval_count = models.PositiveIntegerField(
        default=1,
        help_text=_("Number of intervals between billings"),
    )

    trial_period_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text=_(
            "Free trial days granted on first checkout. Leave blank for no trial."
        ),
    )

    is_active = models.BooleanField(default=True)

    access_group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text=_("Group granted while this price is active"),
    )

    def __str__(self) -> str:
        return self.nickname or self.stripe_price_id
