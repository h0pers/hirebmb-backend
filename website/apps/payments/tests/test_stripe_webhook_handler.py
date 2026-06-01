from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    StripeCustomerFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.handlers.stripe_webhook_handler import StripeWebhookHandler
from apps.payments.models import Price, Product, Subscription

pytestmark = pytest.mark.django_db


def _event(event_type, data_obj):
    return SimpleNamespace(type=event_type, data=SimpleNamespace(object=data_obj))


class _ItemsList:
    def __init__(self, items):
        self.data = list(items)

    def __iter__(self):
        return iter(self.data)


def _stripe_item(
    *,
    stripe_id="si_1",
    price_id="price_1",
    quantity=1,
    period_start=1_700_000_000,
    period_end=1_702_592_000,
):
    return SimpleNamespace(
        id=stripe_id,
        price=SimpleNamespace(id=price_id),
        quantity=quantity,
        current_period_start=period_start,
        current_period_end=period_end,
    )


def _stripe_sub(
    *,
    stripe_id="sub_1",
    customer_id="cus_1",
    status="active",
    items=None,
    cancel_at_period_end=False,
    canceled_at=None,
    trial_start=None,
    trial_end=None,
    metadata=None,
    latest_invoice=None,
):
    items_list = _ItemsList(items or [_stripe_item()])
    mock = MagicMock()
    mock.id = stripe_id
    mock.customer = customer_id
    mock.status = status
    mock.cancel_at_period_end = cancel_at_period_end
    mock.canceled_at = canceled_at
    mock.trial_start = trial_start
    mock.trial_end = trial_end
    mock.metadata = metadata or {}
    mock.latest_invoice = latest_invoice
    mock.__getitem__.side_effect = lambda key: items_list if key == "items" else None
    return mock


@pytest.fixture
def world():
    plan = PlanFactory(slug="pro", is_active=True)
    PlanFactory(slug="free", is_default_free=True, is_active=True)
    product = ProductFactory(stripe_product_id="prod_1", plan=plan)
    price = PriceFactory(stripe_price_id="price_1", product=product)
    customer = StripeCustomerFactory(stripe_customer_id="cus_1")
    return SimpleNamespace(plan=plan, product=product, price=price, customer=customer)


class TestHandleDispatch:
    def test_unknown_event_logs_and_returns(self, caplog):
        event = _event("invoice.weird", SimpleNamespace(id="evt_x"))
        handler = StripeWebhookHandler(event)
        with caplog.at_level("DEBUG"):
            handler.handle()
        assert "Unhandled event type" in caplog.text

    def test_dispatch_calls_registered_handler(self, mocker):
        event = _event(
            "customer.subscription.created",
            SimpleNamespace(id="sub_1"),
        )
        handler = StripeWebhookHandler(event)
        spy = mocker.patch.object(handler, "_handle_subscription_created")
        handler._registry["customer.subscription.created"] = spy
        handler.handle()
        spy.assert_called_once()


class TestSubscriptionCreated:
    def test_retrieves_and_subscribes(self, world, mocker):
        fresh = _stripe_sub(stripe_id="sub_new")
        mocker.patch("stripe.Subscription.retrieve", return_value=fresh)
        event = _event("customer.subscription.created", SimpleNamespace(id="sub_new"))
        StripeWebhookHandler(event).handle()
        assert Subscription.objects.filter(stripe_subscription_id="sub_new").exists()


class TestSubscriptionUpdated:
    def test_syncs_existing(self, world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1",
            customer=world.customer,
            status="incomplete",
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=world.price,
            stripe_subscription_item_id="si_1",
        )
        fresh = _stripe_sub(status="active")
        mocker.patch("stripe.Subscription.retrieve", return_value=fresh)
        event = _event("customer.subscription.updated", SimpleNamespace(id="sub_1"))
        StripeWebhookHandler(event).handle()
        sub.refresh_from_db()
        assert sub.status == "active"

    def test_backfills_when_missing(self, world, mocker):
        fresh = _stripe_sub(stripe_id="sub_unknown")
        mocker.patch("stripe.Subscription.retrieve", return_value=fresh)
        event = _event(
            "customer.subscription.updated",
            SimpleNamespace(id="sub_unknown"),
        )
        StripeWebhookHandler(event).handle()
        assert Subscription.objects.filter(
            stripe_subscription_id="sub_unknown"
        ).exists()


class TestSubscriptionDeleted:
    def test_routes_through_sync_path(self, world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1",
            customer=world.customer,
            status="active",
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=world.price,
            stripe_subscription_item_id="si_1",
        )
        fresh = _stripe_sub(status="canceled")
        mocker.patch("stripe.Subscription.retrieve", return_value=fresh)
        event = _event("customer.subscription.deleted", SimpleNamespace(id="sub_1"))
        StripeWebhookHandler(event).handle()
        sub.refresh_from_db()
        assert sub.status == "canceled"


class TestProductEvents:
    def test_created_upserts(self, world, mocker):
        stripe_product = SimpleNamespace(
            id="prod_new",
            name="New Product",
            description="desc",
            active=True,
            metadata={"plan": "pro"},
        )
        mocker.patch("stripe.Product.retrieve", return_value=stripe_product)
        event = _event("product.created", SimpleNamespace(id="prod_new"))
        StripeWebhookHandler(event).handle()
        assert Product.objects.filter(stripe_product_id="prod_new").exists()

    def test_updated_modifies(self, world, mocker):
        stripe_product = SimpleNamespace(
            id="prod_1",
            name="Renamed",
            description="",
            active=False,
            metadata={},
        )
        mocker.patch("stripe.Product.retrieve", return_value=stripe_product)
        event = _event("product.updated", SimpleNamespace(id="prod_1"))
        StripeWebhookHandler(event).handle()
        world.product.refresh_from_db()
        assert world.product.name == "Renamed"
        assert world.product.is_active is False

    def test_deleted_hard_deletes(self, world):
        event = _event("product.deleted", SimpleNamespace(id="prod_1"))
        StripeWebhookHandler(event).handle()
        assert not Product.objects.filter(stripe_product_id="prod_1").exists()

    def test_deleted_missing_is_noop(self, world):
        event = _event("product.deleted", SimpleNamespace(id="prod_nope"))
        StripeWebhookHandler(event).handle()


class TestPriceEvents:
    def test_created_upserts(self, world, mocker):
        stripe_price = SimpleNamespace(
            id="price_new",
            product="prod_1",
            unit_amount=1999,
            currency="usd",
            active=True,
            recurring={"interval": "month", "interval_count": 1},
        )
        mocker.patch("stripe.Price.retrieve", return_value=stripe_price)
        event = _event("price.created", SimpleNamespace(id="price_new"))
        StripeWebhookHandler(event).handle()
        assert Price.objects.filter(stripe_price_id="price_new").exists()

    def test_updated_modifies(self, world, mocker):
        stripe_price = SimpleNamespace(
            id="price_1",
            product="prod_1",
            unit_amount=5000,
            currency="usd",
            active=False,
            recurring={"interval": "year", "interval_count": 1},
        )
        mocker.patch("stripe.Price.retrieve", return_value=stripe_price)
        event = _event("price.updated", SimpleNamespace(id="price_1"))
        StripeWebhookHandler(event).handle()
        world.price.refresh_from_db()
        assert world.price.is_active is False
        assert world.price.recurring_interval == "year"

    def test_deleted_hard_deletes(self, world):
        event = _event("price.deleted", SimpleNamespace(id="price_1"))
        StripeWebhookHandler(event).handle()
        assert not Price.objects.filter(stripe_price_id="price_1").exists()

    def test_backfills_missing_product(self, world, mocker):
        stripe_price = SimpleNamespace(
            id="price_orphan",
            product="prod_missing",
            unit_amount=1000,
            currency="usd",
            active=True,
            recurring={"interval": "month", "interval_count": 1},
        )
        stripe_product = SimpleNamespace(
            id="prod_missing",
            name="Backfilled",
            description="",
            active=True,
            metadata={},
        )
        mocker.patch("stripe.Price.retrieve", return_value=stripe_price)
        mocker.patch("stripe.Product.retrieve", return_value=stripe_product)
        event = _event("price.created", SimpleNamespace(id="price_orphan"))
        StripeWebhookHandler(event).handle()
        assert Product.objects.filter(stripe_product_id="prod_missing").exists()
        assert Price.objects.filter(stripe_price_id="price_orphan").exists()
