import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import PriceFactory, StripeCustomerFactory
from apps.payments.services.stripe.checkout_service import (
    CheckoutData,
    StripeCheckoutService,
)

pytestmark = pytest.mark.django_db


def _checkout_data(user, *, trial_days=None, has_used_trial=False, promo=True):
    customer = StripeCustomerFactory(
        user=user, stripe_customer_id="cus_x", has_used_trial=has_used_trial
    )
    price = PriceFactory(stripe_price_id="price_x", trial_period_days=trial_days)
    return CheckoutData(
        user=user,
        price=price,
        stripe_customer=customer,
        success_url="https://x/success",
        cancel_url="https://x/cancel",
        allow_promotion_codes=promo,
    )


class TestTrialEligibility:
    def test_eligible_when_trial_days_set_and_not_used(self):
        user = UserFactory()
        data = _checkout_data(user, trial_days=14, has_used_trial=False)
        assert StripeCheckoutService._is_trial_eligible(data) is True

    def test_not_eligible_when_trial_days_none(self):
        user = UserFactory()
        data = _checkout_data(user, trial_days=None, has_used_trial=False)
        assert StripeCheckoutService._is_trial_eligible(data) is False

    def test_not_eligible_when_trial_used(self):
        user = UserFactory()
        data = _checkout_data(user, trial_days=14, has_used_trial=True)
        assert StripeCheckoutService._is_trial_eligible(data) is False


class TestCreateSubscriptionCheckout:
    def test_builds_payload(self, mocker):
        user = UserFactory()
        data = _checkout_data(user, trial_days=None)
        session = mocker.Mock()
        create = mocker.patch("stripe.checkout.Session.create", return_value=session)

        StripeCheckoutService.create_subscription_checkout(data)

        create.assert_called_once()
        kwargs = create.call_args.kwargs
        assert kwargs["mode"] == "subscription"
        assert kwargs["customer"] == "cus_x"
        assert kwargs["client_reference_id"] == str(user.pk)
        assert kwargs["line_items"] == [{"price": "price_x", "quantity": 1}]
        assert kwargs["success_url"] == "https://x/success"
        assert kwargs["cancel_url"] == "https://x/cancel"
        assert kwargs["allow_promotion_codes"] is True

    def test_subscription_data_includes_trial_when_eligible(self, mocker):
        user = UserFactory()
        data = _checkout_data(user, trial_days=14, has_used_trial=False)
        create = mocker.patch(
            "stripe.checkout.Session.create", return_value=mocker.Mock()
        )

        StripeCheckoutService.create_subscription_checkout(data)

        kwargs = create.call_args.kwargs
        assert kwargs["subscription_data"] == {"trial_period_days": 14}

    def test_subscription_data_empty_when_ineligible(self, mocker):
        user = UserFactory()
        data = _checkout_data(user, trial_days=None)
        create = mocker.patch(
            "stripe.checkout.Session.create", return_value=mocker.Mock()
        )

        StripeCheckoutService.create_subscription_checkout(data)

        assert create.call_args.kwargs["subscription_data"] == {}

    def test_allow_promotion_codes_honored(self, mocker):
        user = UserFactory()
        data = _checkout_data(user, trial_days=None, promo=False)
        create = mocker.patch(
            "stripe.checkout.Session.create", return_value=mocker.Mock()
        )

        StripeCheckoutService.create_subscription_checkout(data)

        assert create.call_args.kwargs["allow_promotion_codes"] is False
