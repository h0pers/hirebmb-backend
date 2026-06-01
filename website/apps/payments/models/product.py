from django.db import models
from django.utils.translation import gettext_lazy as _
from ordered_model.models import OrderedModel

from apps.core.models import ActivatableModel, DescriptiveModel, TimestampModel

from .feature import MarketingFeature
from .plan import Plan


class ProductQuerySet(models.QuerySet):
    def subscriptions(self):
        return self.filter(plan__isnull=False)

    def standalone(self):
        return self.filter(plan__isnull=True)

    def published(self):
        return self.filter(
            is_active=True,
            is_public=True,
        )


class ProductManager(models.Manager.from_queryset(ProductQuerySet)):
    pass


class PublishedProductManager(ProductManager):
    def get_queryset(self):
        return super().get_queryset().published()


class Product(ActivatableModel, DescriptiveModel, TimestampModel):
    """Billable SKU corresponding to a Stripe Product. Marketing copy + features."""

    stripe_product_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name=_("Stripe product ID"),
        help_text=_("Stripe product identifier"),
    )
    is_popular = models.BooleanField(
        default=False,
        verbose_name=_("Popular"),
    )
    # Used for Global/Internal products e.g. (Unlimited product for administrators' usage only)
    is_public = models.BooleanField(
        default=True,
        verbose_name=_("Public"),
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
        help_text="Service tier granted by subscriptions to this product.",
    )
    marketing_features = models.ManyToManyField(
        MarketingFeature,
        through="ProductMarketingFeature",
        related_name="products",
    )

    objects = ProductManager()
    published_objects = PublishedProductManager()

    def __str__(self) -> str:
        return self.name


class ProductMarketingFeature(OrderedModel):
    """Marketing bullet row attached to a Product with inclusion flag and ordering."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    marketing_feature = models.ForeignKey(MarketingFeature, on_delete=models.CASCADE)
    is_included = models.BooleanField(default=True)

    order_with_respect_to = "product"

    class Meta(OrderedModel.Meta):
        ordering = ["product", "order"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "marketing_feature"],
                name="unique_product_marketing_feature",
            ),
        ]

    def __str__(self) -> str:
        """E.g. ``Pro Monthly - Unlimited achievements``."""
        return f"{self.product} - {self.marketing_feature}"
