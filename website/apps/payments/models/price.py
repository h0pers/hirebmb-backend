from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from djmoney.models.fields import MoneyField

from apps.core.models import ActivatableModel, TimestampModel

from .product import Product


class PriceQuerySet(models.QuerySet):
    def displayable(self):
        return self.filter(
            is_active=True,
            product__is_active=True,
            product__is_public=True,
            product__plan__is_active=True,
            product__plan__is_public=True,
        )

    def available_for_checkout(self):
        return self.filter(
            is_active=True,
            product__is_active=True,
            product__is_public=True,
            product__plan__is_active=True,
            product__plan__is_public=True,
        ).exclude(product__plan__is_default_free=True)


class PriceManager(models.Manager.from_queryset(PriceQuerySet)):
    pass


class DisplayPriceManager(PriceManager):
    def get_queryset(self):
        return super().get_queryset().displayable()


class CheckoutPriceManager(PriceManager):
    def get_queryset(self):
        return super().get_queryset().available_for_checkout()


class Price(ActivatableModel, TimestampModel):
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
        verbose_name=_("Stripe price ID"),
        help_text=_("Stripe price identifier"),
    )
    amount = MoneyField(
        max_digits=12,
        decimal_places=2,
        default_currency="USD",
        help_text=_("Price amount and currency"),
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

    objects = PriceManager()
    display_objects = DisplayPriceManager()
    checkout_objects = CheckoutPriceManager()

    def __str__(self) -> str:
        return self.stripe_price_id
