from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel


class StripeCustomer(TimestampModel):
    """
    Links an internal user to a Stripe Customer
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stripe_customer",
    )
    stripe_customer_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name=_("Stripe customer ID"),
        help_text=_("Stripe customer identifier"),
    )
    has_used_trial = models.BooleanField(
        default=False,
        verbose_name=_("Used trial before"),
        help_text=_("Set once this customer has ever had a trialing subscription."),
    )

    def __str__(self) -> str:
        return f"{self.user} ({self.stripe_customer_id})"
