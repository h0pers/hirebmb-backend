import factory
from factory.django import DjangoModelFactory

from apps.payments.models import MarketingFeature


class MarketingFeatureFactory(DjangoModelFactory):
    class Meta:
        model = MarketingFeature

    text = factory.Sequence(lambda n: f"Feature {n}")
