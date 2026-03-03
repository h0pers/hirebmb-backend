from django.db import models

from apps.core.models import DescriptiveModel, TimestampModel


class Product(DescriptiveModel, TimestampModel):
    """
    Billable product corresponding to a Stripe Product
    """

    stripe_product_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Stripe product identifier",
    )
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return self.name
