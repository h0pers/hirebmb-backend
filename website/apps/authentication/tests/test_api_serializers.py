import pytest
from allauth.account.models import EmailAddress

from apps.authentication.api.v1.serializers import (
    EmailAddressSerializer,
    UserSerializer,
)
from apps.authentication.factories.user import UserFactory
from apps.payments.api.permissions import Feature
from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    StripeCustomerFactory,
)

pytestmark = pytest.mark.django_db


class TestEmailAddressSerializer:
    def test_serializes_fields(self):
        user = UserFactory()
        addr = EmailAddress.objects.create(
            user=user, email="a@b.com", verified=False, primary=False
        )
        data = EmailAddressSerializer(addr).data
        assert data == {
            "id": addr.pk,
            "email": "a@b.com",
            "verified": False,
            "primary": False,
        }

    def test_all_fields_read_only(self):
        ser = EmailAddressSerializer(
            data={"email": "x@y.com", "verified": True, "primary": True}
        )
        assert ser.is_valid()
        assert ser.validated_data == {}


class TestUserSerializer:
    def test_includes_extra_fields(self):
        user = UserFactory()
        StripeCustomerFactory(user=user, has_used_trial=False)
        data = UserSerializer(user).data
        assert "is_trial_eligible" in data
        assert "pending_email" in data
        assert "subscription_features" in data
        assert "plan" in data

    def test_is_trial_eligible_when_stripe_customer_missing(self):
        user = UserFactory()
        data = UserSerializer(user).data
        assert data["is_trial_eligible"] is True

    def test_is_trial_eligible_reflects_flag(self):
        user = UserFactory()
        StripeCustomerFactory(user=user, has_used_trial=True)
        data = UserSerializer(user).data
        assert data["is_trial_eligible"] is False

    def test_pending_email_none_when_no_pending(self):
        user = UserFactory()
        data = UserSerializer(user).data
        assert data["pending_email"] is None

    def test_pending_email_present(self):
        user = UserFactory()
        pending = EmailAddress.objects.create(
            user=user, email="pend@example.com", verified=False, primary=False
        )
        data = UserSerializer(user).data
        assert data["pending_email"] is not None
        assert data["pending_email"]["email"] == "pend@example.com"
        assert data["pending_email"]["id"] == pending.pk

    def test_subscription_features_dict_returned(self):
        user = UserFactory()
        data = UserSerializer(user).data
        features = data["subscription_features"]
        assert isinstance(features, dict)
        # default user has no plan + no default-free plan -> all False
        assert all(v is False for v in features.values())
        assert {f.name.lower() for f in Feature} <= set(features.keys())

    def test_plan_none_when_user_has_no_plan(self):
        user = UserFactory()
        data = UserSerializer(user).data
        assert data["plan"] is None

    def test_plan_serialized_when_set(self):
        plan = PlanFactory(slug="pro", name="Pro")
        ProductFactory(plan=plan)
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        data = UserSerializer(user).data
        assert data["plan"] is not None
        assert data["plan"]["slug"] == "pro"

    def test_plan_falls_back_to_default_free(self):
        free = PlanFactory(slug="free", is_default_free=True)
        PriceFactory(product=ProductFactory(plan=free))
        user = UserFactory()
        data = UserSerializer(user).data
        assert data["plan"] is not None
        assert data["plan"]["slug"] == "free"
