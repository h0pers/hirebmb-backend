import pytest

from apps.payments.factories import MarketingFeatureFactory

pytestmark = pytest.mark.django_db


def test_marketing_feature_str_returns_text():
    feature = MarketingFeatureFactory(text="Unlimited achievements")
    assert str(feature) == "Unlimited achievements"
