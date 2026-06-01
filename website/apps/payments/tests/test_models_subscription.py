import pytest

from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    StripeCustomerFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.models import Subscription, SubscriptionItem

pytestmark = pytest.mark.django_db


class TestSubscription:
    def test_str_format(self):
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_abc", status=Subscription.Status.ACTIVE
        )
        assert str(sub) == "sub_abc (active)"

    @pytest.mark.parametrize(
        "status",
        [
            Subscription.Status.TRIALING,
            Subscription.Status.ACTIVE,
            Subscription.Status.PAST_DUE,
        ],
    )
    def test_active_status_includes(self, status):
        sub = SubscriptionFactory(stripe_subscription_id=f"sub_{status}", status=status)
        assert sub in Subscription.objects.active_status()

    @pytest.mark.parametrize(
        "status",
        [
            Subscription.Status.INCOMPLETE,
            Subscription.Status.INCOMPLETE_EXPIRED,
            Subscription.Status.CANCELED,
            Subscription.Status.UNPAID,
        ],
    )
    def test_active_status_excludes(self, status):
        sub = SubscriptionFactory(stripe_subscription_id=f"sub_{status}", status=status)
        assert sub not in Subscription.objects.active_status()

    def test_active_filters_customer_and_orders_by_period_end_desc(self):
        from datetime import UTC, datetime, timedelta

        customer = StripeCustomerFactory(stripe_customer_id="cus_a")
        other = StripeCustomerFactory(stripe_customer_id="cus_b")
        now = datetime.now(UTC)
        older = SubscriptionFactory(
            stripe_subscription_id="sub_old",
            customer=customer,
            status=Subscription.Status.ACTIVE,
            current_period_end=now + timedelta(days=1),
        )
        newer = SubscriptionFactory(
            stripe_subscription_id="sub_new",
            customer=customer,
            status=Subscription.Status.ACTIVE,
            current_period_end=now + timedelta(days=30),
        )
        SubscriptionFactory(
            stripe_subscription_id="sub_other",
            customer=other,
            status=Subscription.Status.ACTIVE,
        )

        assert list(Subscription.objects.active(customer)) == [newer, older]

    def test_active_statuses_constant(self):
        assert set(Subscription.ACTIVE_STATUSES) == {
            Subscription.Status.TRIALING,
            Subscription.Status.ACTIVE,
            Subscription.Status.PAST_DUE,
        }


class TestSubscriptionItem:
    def test_str_format(self):
        sub = SubscriptionFactory(stripe_subscription_id="sub_x")
        item = SubscriptionItemFactory(subscription=sub, quantity=3)
        assert str(item) == f"{sub.id} x 3"

    def test_renewable_requires_all_active(self):
        plan = PlanFactory(slug="renewable", is_active=True)
        product = ProductFactory(
            stripe_product_id="prod_renewable", plan=plan, is_active=True
        )
        price = PriceFactory(
            stripe_price_id="price_renewable", product=product, is_active=True
        )
        item = SubscriptionItemFactory(
            stripe_subscription_item_id="si_renewable", price=price
        )
        assert item in SubscriptionItem.objects.renewable()

    @pytest.mark.parametrize(
        "field",
        ["price_active", "product_active", "plan_active"],
    )
    def test_renewable_excludes_when_any_inactive(self, field):
        plan = PlanFactory(slug=f"plan-{field}", is_active=field != "plan_active")
        product = ProductFactory(
            stripe_product_id=f"prod-{field}",
            plan=plan,
            is_active=field != "product_active",
        )
        price = PriceFactory(
            stripe_price_id=f"price-{field}",
            product=product,
            is_active=field != "price_active",
        )
        item = SubscriptionItemFactory(
            stripe_subscription_item_id=f"si-{field}", price=price
        )
        assert item not in SubscriptionItem.objects.renewable()
