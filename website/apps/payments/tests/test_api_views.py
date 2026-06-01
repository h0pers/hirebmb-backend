from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    StripeCustomerFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.models import Subscription

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return UserFactory()


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def world(user):
    plan = PlanFactory(slug="pro", is_active=True)
    product = ProductFactory(stripe_product_id="prod_1", plan=plan)
    price = PriceFactory(stripe_price_id="price_1", product=product)
    customer = StripeCustomerFactory(user=user, stripe_customer_id="cus_1")
    return SimpleNamespace(plan=plan, product=product, price=price, customer=customer)


def _active_sub(customer, price, *, cancel_at_period_end=False):
    sub = SubscriptionFactory(
        customer=customer,
        stripe_subscription_id="sub_active",
        status=Subscription.Status.ACTIVE,
        cancel_at_period_end=cancel_at_period_end,
    )
    SubscriptionItemFactory(
        subscription=sub,
        price=price,
        stripe_subscription_item_id="si_active",
    )
    return sub


class TestUserQuotas:
    def test_requires_auth(self):
        url = reverse("api:payments:v1:quotas")
        response = APIClient().get(url)
        assert response.status_code == 401

    def test_returns_snapshot(self, auth_client, user, mocker):
        snapshot = SimpleNamespace(
            server_time=__import__("datetime").datetime.now(__import__("datetime").UTC),
            metrics=[],
        )
        mocker.patch(
            "apps.payments.api.v1.views.QuotaService.snapshot",
            return_value=snapshot,
        )
        url = reverse("api:payments:v1:quotas")
        response = auth_client.get(url)
        assert response.status_code == 200
        assert "metrics" in response.data


class TestPlanListView:
    def test_anonymous_allowed(self, world):
        url = reverse("api:payments:v1:plan-list")
        response = APIClient().get(url)
        assert response.status_code == 200


class TestCheckoutView:
    def test_requires_auth(self):
        url = reverse("api:payments:v1:checkout-session")
        response = APIClient().post(url, data={"price_id": "price_x"})
        assert response.status_code == 401

    def test_creates_checkout_session(self, auth_client, world, mocker):
        mocker.patch(
            "apps.payments.api.v1.serializers.checkout.StripeCustomerService.get_or_create_customer",
            return_value=(world.customer, False),
        )
        session = MagicMock(url="https://stripe.example/checkout")
        mocker.patch(
            "apps.payments.api.v1.views.StripeCheckoutService.create_subscription_checkout",
            return_value=session,
        )
        url = reverse("api:payments:v1:checkout-session")
        response = auth_client.post(url, data={"price_id": "price_1"})
        assert response.status_code == 200
        assert response.data["checkout_url"] == "https://stripe.example/checkout"

    @override_settings(
        PAYMENTS_CHECKOUT_SUCCESS_URL_NAME="api:payments:v1:plan-list",
        PAYMENTS_CHECKOUT_CANCEL_URL_NAME="api:payments:v1:current-subscription",
    )
    def test_uses_configured_return_urls(self, auth_client, world, mocker):
        mocker.patch(
            "apps.payments.api.v1.serializers.checkout.StripeCustomerService.get_or_create_customer",
            return_value=(world.customer, False),
        )
        session = MagicMock(url="https://stripe.example/checkout")
        create_checkout = mocker.patch(
            "apps.payments.api.v1.views.StripeCheckoutService.create_subscription_checkout",
            return_value=session,
        )
        url = reverse("api:payments:v1:checkout-session")
        response = auth_client.post(url, data={"price_id": "price_1"})
        data = create_checkout.call_args.kwargs["data"]
        assert response.status_code == 200
        assert data.success_url == "http://testserver/api/v1/payments/plans/"
        assert data.cancel_url == "http://testserver/api/v1/payments/subscription/"

    def test_rejects_when_active_subscription_exists(self, auth_client, world, mocker):
        _active_sub(world.customer, world.price)
        mocker.patch(
            "apps.payments.api.v1.serializers.checkout.StripeCustomerService.get_or_create_customer",
            return_value=(world.customer, False),
        )
        url = reverse("api:payments:v1:checkout-session")
        response = auth_client.post(url, data={"price_id": "price_1"})
        assert response.status_code == 400


class TestCustomerPortalView:
    def test_requires_auth(self):
        url = reverse("api:payments:v1:customer-portal")
        response = APIClient().post(url)
        assert response.status_code == 401

    def test_creates_portal_session(self, auth_client, world, mocker):
        session = MagicMock(url="https://stripe.example/portal")
        mocker.patch(
            "apps.payments.api.v1.views.StripeCustomerPortalService.create_customer_portal_session",
            return_value=session,
        )
        url = reverse("api:payments:v1:customer-portal")
        response = auth_client.post(url)
        assert response.status_code == 200
        assert response.data["portal_url"] == "https://stripe.example/portal"

    @override_settings(
        PAYMENTS_CUSTOMER_PORTAL_RETURN_URL_NAME="api:payments:v1:plan-list"
    )
    def test_uses_configured_return_url(self, auth_client, world, mocker):
        session = MagicMock(url="https://stripe.example/portal")
        create_portal = mocker.patch(
            "apps.payments.api.v1.views.StripeCustomerPortalService.create_customer_portal_session",
            return_value=session,
        )
        url = reverse("api:payments:v1:customer-portal")
        response = auth_client.post(url)
        dto = create_portal.call_args.args[0]
        assert response.status_code == 200
        assert dto.return_url == "http://testserver/api/v1/payments/plans/"


class TestCurrentSubscriptionView:
    def test_404_when_no_subscription(self, auth_client, world):
        url = reverse("api:payments:v1:current-subscription")
        response = auth_client.get(url)
        assert response.status_code == 404

    def test_returns_subscription(self, auth_client, world):
        _active_sub(world.customer, world.price)
        url = reverse("api:payments:v1:current-subscription")
        response = auth_client.get(url)
        assert response.status_code == 200
        assert response.data["stripe_subscription_id"] == "sub_active"


class TestCancelSubscriptionView:
    def test_400_when_no_active_subscription(self, auth_client, world):
        url = reverse("api:payments:v1:cancel-subscription")
        response = auth_client.post(url)
        assert response.status_code == 400

    def test_400_when_already_canceled(self, auth_client, world):
        _active_sub(world.customer, world.price, cancel_at_period_end=True)
        url = reverse("api:payments:v1:cancel-subscription")
        response = auth_client.post(url)
        assert response.status_code == 400

    def test_cancels(self, auth_client, world, mocker):
        _active_sub(world.customer, world.price)
        cancel = mocker.patch(
            "apps.payments.api.v1.views.StripeSubscriptionService.cancel_subscription"
        )
        url = reverse("api:payments:v1:cancel-subscription")
        response = auth_client.post(url)
        assert response.status_code == 204
        cancel.assert_called_once()


class TestRenewSubscriptionView:
    def test_400_when_no_active_subscription(self, auth_client, world):
        url = reverse("api:payments:v1:renew-subscription")
        response = auth_client.post(url)
        assert response.status_code == 400

    def test_400_when_not_canceled(self, auth_client, world):
        _active_sub(world.customer, world.price, cancel_at_period_end=False)
        url = reverse("api:payments:v1:renew-subscription")
        response = auth_client.post(url)
        assert response.status_code == 400

    def test_400_when_plan_not_renewable(self, auth_client, world):
        world.price.is_active = False
        world.price.save()
        _active_sub(world.customer, world.price, cancel_at_period_end=True)
        url = reverse("api:payments:v1:renew-subscription")
        response = auth_client.post(url)
        assert response.status_code == 400

    def test_renews(self, auth_client, world, mocker):
        _active_sub(world.customer, world.price, cancel_at_period_end=True)
        renew = mocker.patch(
            "apps.payments.api.v1.views.StripeSubscriptionService.renew_subscription"
        )
        url = reverse("api:payments:v1:renew-subscription")
        response = auth_client.post(url)
        assert response.status_code == 204
        renew.assert_called_once()


class TestSwitchSubscriptionView:
    def test_400_when_no_active_subscription(self, auth_client, world):
        url = reverse("api:payments:v1:switch-subscription")
        response = auth_client.post(url, data={"price_id": "price_1"})
        assert response.status_code == 400

    def test_400_when_switching_to_same_price(self, auth_client, world):
        _active_sub(world.customer, world.price)
        url = reverse("api:payments:v1:switch-subscription")
        response = auth_client.post(url, data={"price_id": "price_1"})
        assert response.status_code == 400

    def test_switches(self, auth_client, world, mocker):
        _active_sub(world.customer, world.price)
        new_price = PriceFactory(stripe_price_id="price_new", product=world.product)
        switch = mocker.patch(
            "apps.payments.api.v1.views.StripeSubscriptionService.switch_subscription",
            return_value="cs_xyz",
        )
        url = reverse("api:payments:v1:switch-subscription")
        response = auth_client.post(url, data={"price_id": new_price.stripe_price_id})
        assert response.status_code == 200
        assert response.data["client_secret"] == "cs_xyz"
        switch.assert_called_once()


class TestSwitchSubscriptionPreviewView:
    def test_400_when_no_active_subscription(self, auth_client, world):
        url = reverse("api:payments:v1:preview-switch-subscription")
        response = auth_client.get(url, data={"price_id": "price_1"})
        assert response.status_code == 400

    def test_returns_preview(self, auth_client, world, mocker):
        _active_sub(world.customer, world.price)
        new_price = PriceFactory(stripe_price_id="price_new", product=world.product)
        invoice = {
            "currency": "usd",
            "amount_due": 500,
            "total": 500,
            "starting_balance": 0,
            "ending_balance": 0,
            "lines": {"data": []},
        }
        mocker.patch(
            "apps.payments.api.v1.views.StripeSubscriptionService.preview_subscription_switch",
            return_value=invoice,
        )
        url = reverse("api:payments:v1:preview-switch-subscription")
        response = auth_client.get(url, data={"price_id": new_price.stripe_price_id})
        assert response.status_code == 200
        assert response.data["amount_due"] == 500
        assert response.data["will_charge_now"] is True
        assert response.data["proration_lines"] == []
