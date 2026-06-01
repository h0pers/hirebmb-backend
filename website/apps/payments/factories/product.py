import factory
from factory.django import DjangoModelFactory

from apps.payments.factories.feature import MarketingFeatureFactory
from apps.payments.factories.plan import PlanFactory
from apps.payments.models import Product, ProductMarketingFeature


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = Product
        django_get_or_create = ("stripe_product_id",)

    name = factory.Sequence(lambda n: f"Product {n}")
    description = ""
    stripe_product_id = factory.Sequence(lambda n: f"prod_{n}")
    is_active = True
    is_popular = False
    plan = factory.SubFactory(PlanFactory)


class ProductMarketingFeatureFactory(DjangoModelFactory):
    class Meta:
        model = ProductMarketingFeature

    product = factory.SubFactory(ProductFactory)
    marketing_feature = factory.SubFactory(MarketingFeatureFactory)
    is_included = True
