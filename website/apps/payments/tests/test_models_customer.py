import pytest
from django.db import IntegrityError, transaction

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import StripeCustomerFactory
from apps.payments.models import StripeCustomer

pytestmark = pytest.mark.django_db


def test_str_format():
    user = UserFactory(email="alice@example.com")
    customer = StripeCustomerFactory(user=user, stripe_customer_id="cus_abc")
    assert str(customer) == f"{user} (cus_abc)"


def test_one_to_one_user_enforced():
    user = UserFactory()
    StripeCustomerFactory(user=user, stripe_customer_id="cus_a")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StripeCustomerFactory(user=user, stripe_customer_id="cus_b")


def test_stripe_customer_id_unique():
    StripeCustomerFactory(stripe_customer_id="cus_dup")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StripeCustomer.objects.create(
                user=UserFactory(email="other@example.com"),
                stripe_customer_id="cus_dup",
            )


def test_has_used_trial_defaults_false():
    customer = StripeCustomerFactory()
    assert customer.has_used_trial is False
