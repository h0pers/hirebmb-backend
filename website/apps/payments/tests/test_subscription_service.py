from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.exceptions import SubscriptionsNoItemsError
from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    StripeCustomerFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.models import Subscription, SubscriptionItem
from apps.payments.services.stripe.subscription_service import (
    StripeSubscriptionService,
)

pytestmark = pytest.mark.django_db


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
def setup_world():
    plan = PlanFactory(slug="pro", is_active=True)
    default_free = PlanFactory(slug="free", is_default_free=True, is_active=True)
    product = ProductFactory(stripe_product_id="prod_1", plan=plan)
    price = PriceFactory(stripe_price_id="price_1", product=product)
    user = UserFactory()
    customer = StripeCustomerFactory(user=user, stripe_customer_id="cus_1")
    return SimpleNamespace(
        plan=plan,
        default_free=default_free,
        product=product,
        price=price,
        user=user,
        customer=customer,
    )


class TestToDatetime:
    def test_none_returns_none(self):
        assert StripeSubscriptionService._to_datetime(None) is None

    def test_timestamp_returns_utc_datetime(self):
        assert StripeSubscriptionService._to_datetime(0) == datetime(
            1970, 1, 1, tzinfo=UTC
        )


class TestBackfill:
    def test_creates_when_missing(self, setup_world):
        stripe_sub = _stripe_sub()
        sub = StripeSubscriptionService.backfill(stripe_sub)
        assert sub.stripe_subscription_id == "sub_1"
        assert sub.status == "active"
        assert sub.items.count() == 1

    def test_updates_when_present(self, setup_world):
        StripeSubscriptionService.backfill(_stripe_sub(status="incomplete"))
        sub = StripeSubscriptionService.backfill(_stripe_sub(status="active"))
        assert sub.status == "active"
        assert Subscription.objects.filter(stripe_subscription_id="sub_1").count() == 1


class TestSubscribe:
    def test_marks_trial_used_when_status_trialing(self, setup_world):
        stripe_sub = _stripe_sub(status="trialing")
        sub = StripeSubscriptionService.subscribe(stripe_sub)
        sub.customer.refresh_from_db()
        assert sub.customer.has_used_trial is True

    def test_does_not_mark_trial_used_when_active(self, setup_world):
        stripe_sub = _stripe_sub(status="active")
        sub = StripeSubscriptionService.subscribe(stripe_sub)
        sub.customer.refresh_from_db()
        assert sub.customer.has_used_trial is False

    def test_emits_subscription_started_signal(self, setup_world, mocker):
        mocker.patch(
            "apps.payments.services.stripe.subscription_service.transaction.on_commit",
            side_effect=lambda fn: fn(),
        )
        track = mocker.patch("apps.payments.tracking.TrackingService.track")
        identify = mocker.patch("apps.payments.tracking.TrackingService.identify")
        StripeSubscriptionService.subscribe(_stripe_sub())
        track.assert_called()
        identify.assert_called()


class TestSyncSubscription:
    def test_writes_all_fields(self, setup_world):
        stripe_sub = _stripe_sub(
            canceled_at=1_700_000_001,
            trial_start=1_700_000_002,
            trial_end=1_700_000_003,
            metadata={"k": "v"},
            cancel_at_period_end=True,
        )
        sub = StripeSubscriptionService.backfill(stripe_sub)
        sub.refresh_from_db()
        assert sub.customer == setup_world.customer
        assert sub.status == "active"
        assert sub.cancel_at_period_end is True
        assert sub.current_period_start == datetime.fromtimestamp(1_700_000_000, tz=UTC)
        assert sub.current_period_end == datetime.fromtimestamp(1_702_592_000, tz=UTC)
        assert sub.canceled_at == datetime.fromtimestamp(1_700_000_001, tz=UTC)
        assert sub.trial_start == datetime.fromtimestamp(1_700_000_002, tz=UTC)
        assert sub.trial_end == datetime.fromtimestamp(1_700_000_003, tz=UTC)
        assert sub.metadata == {"k": "v"}


class TestSyncSubscriptionItems:
    def test_upserts_and_deletes_missing(self, setup_world):
        other_price = PriceFactory(
            stripe_price_id="price_2", product=setup_world.product
        )
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=other_price,
            stripe_subscription_item_id="si_gone",
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_keep",
        )
        stripe_sub = _stripe_sub(
            items=[_stripe_item(stripe_id="si_keep", price_id="price_1", quantity=5)]
        )
        StripeSubscriptionService.sync_subscription_items(sub, stripe_sub)

        assert not SubscriptionItem.objects.filter(
            stripe_subscription_item_id="si_gone"
        ).exists()
        kept = SubscriptionItem.objects.get(stripe_subscription_item_id="si_keep")
        assert kept.quantity == 5


class TestSyncUserPlan:
    def test_active_status_sets_plan_from_product(self, setup_world):
        sub = StripeSubscriptionService.backfill(_stripe_sub(status="active"))
        sub.customer.user.refresh_from_db()
        assert sub.customer.user.plan == setup_world.plan

    def test_inactive_status_falls_back_to_default_free(self, setup_world):
        sub = StripeSubscriptionService.backfill(_stripe_sub(status="canceled"))
        sub.customer.user.refresh_from_db()
        assert sub.customer.user.plan == setup_world.default_free


class TestCancelSubscription:
    def test_calls_stripe_modify_and_syncs(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1",
            customer=setup_world.customer,
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        modify = mocker.patch(
            "stripe.Subscription.modify",
            return_value=_stripe_sub(cancel_at_period_end=True),
        )
        StripeSubscriptionService.cancel_subscription(sub)
        modify.assert_called_once_with("sub_1", cancel_at_period_end=True)
        sub.refresh_from_db()
        assert sub.cancel_at_period_end is True


class TestRenewSubscription:
    def test_calls_stripe_modify(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        modify = mocker.patch(
            "stripe.Subscription.modify",
            return_value=_stripe_sub(cancel_at_period_end=False),
        )
        StripeSubscriptionService.renew_subscription(sub)
        modify.assert_called_once_with("sub_1", cancel_at_period_end=False)


class TestSwitchSubscription:
    def test_returns_client_secret_when_invoice_open(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        new_price = PriceFactory(
            stripe_price_id="price_new", product=setup_world.product
        )
        invoice = SimpleNamespace(
            status="open",
            confirmation_secret=SimpleNamespace(client_secret="cs_123"),
        )
        mocker.patch(
            "stripe.Subscription.modify",
            return_value=_stripe_sub(latest_invoice=invoice),
        )
        result = StripeSubscriptionService.switch_subscription(sub, new_price)
        assert result == "cs_123"

    def test_returns_none_when_invoice_not_open(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        new_price = PriceFactory(
            stripe_price_id="price_new", product=setup_world.product
        )
        invoice = SimpleNamespace(
            status="paid",
            confirmation_secret=SimpleNamespace(client_secret="cs_123"),
        )
        mocker.patch(
            "stripe.Subscription.modify",
            return_value=_stripe_sub(latest_invoice=invoice),
        )
        result = StripeSubscriptionService.switch_subscription(sub, new_price)
        assert result is None

    def test_raises_when_no_items(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_empty", customer=setup_world.customer
        )
        new_price = PriceFactory(
            stripe_price_id="price_new", product=setup_world.product
        )
        with pytest.raises(SubscriptionsNoItemsError):
            StripeSubscriptionService.switch_subscription(sub, new_price)


class TestPreviewSubscriptionSwitch:
    def test_calls_create_preview_with_shape(self, setup_world, mocker):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        new_price = PriceFactory(
            stripe_price_id="price_new", product=setup_world.product
        )
        preview = mocker.patch(
            "stripe.Invoice.create_preview", return_value=mocker.Mock()
        )
        StripeSubscriptionService.preview_subscription_switch(sub, new_price)
        preview.assert_called_once()
        kwargs = preview.call_args.kwargs
        assert kwargs["customer"] == "cus_1"
        assert kwargs["subscription"] == "sub_1"
        assert kwargs["subscription_details"]["items"] == [
            {"id": "si_1", "price": "price_new"}
        ]
        assert kwargs["subscription_details"]["proration_behavior"] == "always_invoice"

    def test_raises_when_no_items(self, setup_world):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_empty", customer=setup_world.customer
        )
        new_price = PriceFactory(
            stripe_price_id="price_new", product=setup_world.product
        )
        with pytest.raises(SubscriptionsNoItemsError):
            StripeSubscriptionService.preview_subscription_switch(sub, new_price)


class TestGetProduct:
    def test_resolves_via_first_item(self, setup_world):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_1", customer=setup_world.customer
        )
        SubscriptionItemFactory(
            subscription=sub,
            price=setup_world.price,
            stripe_subscription_item_id="si_1",
        )
        assert StripeSubscriptionService.get_product(sub) == setup_world.product
