from django.db import models
from ordered_model.models import OrderedModel, OrderedModelManager, OrderedModelQuerySet

from apps.core.models import DescriptiveModel, TimestampModel


class ProductQuerySet(OrderedModelQuerySet):
    def active(self):
        return self.filter(is_active=True)


class ProductManager(OrderedModelManager.from_queryset(ProductQuerySet)):
    pass


class ActiveProductManager(ProductManager):
    def get_queryset(self):
        return super().get_queryset().active()


class Feature(models.Model):
    """
    Global feature definition reusable across products and other contexts.
    """

    text = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.text


class Product(OrderedModel, DescriptiveModel, TimestampModel):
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
    is_popular = models.BooleanField(default=False)
    features = models.ManyToManyField(
        Feature,
        through="ProductFeature",
        related_name="products",
    )

    objects = ProductManager()
    active_objects = ActiveProductManager()

    class Meta(OrderedModel.Meta, DescriptiveModel.Meta, TimestampModel.Meta):
        ordering = ["order"]

    def __str__(self) -> str:
        return self.name


class ProductFeature(OrderedModel):
    """
    Through model linking a Feature to a Product with an inclusion flag and per-product ordering.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    feature = models.ForeignKey(Feature, on_delete=models.CASCADE)
    is_included = models.BooleanField(default=True)

    order_with_respect_to = "product"

    class Meta(OrderedModel.Meta):
        ordering = ["product", "order"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "feature"], name="unique_product_feature"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product} — {self.feature}"
