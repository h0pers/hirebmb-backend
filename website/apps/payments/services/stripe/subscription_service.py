import logging
from datetime import UTC, datetime

import stripe
from django.db import transaction
from django.db.models import Q
from stripe import Invoice as StripeInvoice
from stripe import Subscription as StripeSubscription

from apps.payments import signals
from apps.payments.exceptions import SubscriptionsNoItemsError
from apps.payments.models import (
    Price,
    Product,
    StripeCustomer,
    Subscription,
    SubscriptionItem,
)
from apps.payments.services.plan_service import PlanService
from apps.payments.services.stripe.customer_service import StripeCustomerService

logger = logging.getLogger(__name__)


class StripeSubscriptionService:
    @staticmethod
    def get_product(subscription: Subscription) -> Product:
        return subscription.items.select_related("price__product").first().price.product

    @classmethod
    @transaction.atomic
    def subscribe(cls, stripe_subscription: StripeSubscription) -> Subscription:
        subscription = cls.backfill(stripe_subscription)
        if stripe_subscription.status == "trialing":
            StripeCustomerService.mark_trial_used(subscription.customer.user)
        transaction.on_commit(
            lambda: signals.subscription_started.send_robust(
                sender=Subscription, subscription=subscription
            )
        )
        return subscription

    @classmethod
    @transaction.atomic
    def backfill(cls, stripe_subscription: StripeSubscription) -> Subscription:
        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription.id
            )
        except Subscription.DoesNotExist:
            subscription = Subscription(stripe_subscription_id=stripe_subscription.id)
        cls.sync_subscription(subscription, stripe_subscription)
        return subscription

    @classmethod
    def cancel_subscription(cls, subscription: Subscription):
        stripe_subscription = stripe.Subscription.modify(
            subscription.stripe_subscription_id,
            cancel_at_period_end=True,
        )
        cls.sync_subscription(subscription, stripe_subscription)
        transaction.on_commit(
            lambda: signals.subscription_cancelled.send_robust(
                sender=Subscription, subscription=subscription
            )
        )

    @classmethod
    def switch_subscription(
        cls, subscription: Subscription, price: Price
    ) -> str | None:
        item = subscription.items.first()
        if item is None:
            raise SubscriptionsNoItemsError(subscription)

        stripe_subscription = stripe.Subscription.modify(
            subscription.stripe_subscription_id,
            expand=["latest_invoice.confirmation_secret"],
            items=[
                {
                    "id": item.stripe_subscription_item_id,
                    "price": price.stripe_price_id,
                }
            ],
            proration_behavior="always_invoice",
            payment_behavior="pending_if_incomplete",
        )
        cls.sync_subscription(subscription, stripe_subscription)
        transaction.on_commit(
            lambda: signals.subscription_switched.send_robust(
                sender=Subscription,
                subscription=subscription,
                new_price=price,
            )
        )
        invoice = stripe_subscription.latest_invoice
        confirmation_secret = invoice.confirmation_secret
        if invoice.status == "open" and confirmation_secret:
            return confirmation_secret.client_secret
        return None

    @staticmethod
    def preview_subscription_switch(
        subscription: Subscription, price: Price
    ) -> StripeInvoice:
        item = subscription.items.first()
        if item is None:
            raise SubscriptionsNoItemsError(subscription)

        return stripe.Invoice.create_preview(
            customer=subscription.customer.stripe_customer_id,
            subscription=subscription.stripe_subscription_id,
            subscription_details={
                "items": [
                    {
                        "id": item.stripe_subscription_item_id,
                        "price": price.stripe_price_id,
                    }
                ],
                "proration_behavior": "always_invoice",
            },
        )

    @classmethod
    def renew_subscription(cls, subscription: Subscription):
        stripe_subscription = stripe.Subscription.modify(
            subscription.stripe_subscription_id,
            cancel_at_period_end=False,
        )
        cls.sync_subscription(subscription, stripe_subscription)
        transaction.on_commit(
            lambda: signals.subscription_renewed.send_robust(
                sender=Subscription, subscription=subscription
            )
        )

    @classmethod
    @transaction.atomic
    def sync_subscription(
        cls, subscription: Subscription, stripe_subscription: StripeSubscription
    ):
        subscription.customer = StripeCustomer.objects.get(
            stripe_customer_id=stripe_subscription.customer
        )
        subscription.status = stripe_subscription.status
        subscription.cancel_at_period_end = stripe_subscription.cancel_at_period_end
        subscription_item = stripe_subscription["items"].data[0]
        subscription.current_period_start = cls._to_datetime(
            subscription_item.current_period_start
        )
        subscription.current_period_end = cls._to_datetime(
            subscription_item.current_period_end
        )
        subscription.canceled_at = cls._to_datetime(stripe_subscription.canceled_at)
        subscription.trial_start = cls._to_datetime(stripe_subscription.trial_start)
        subscription.trial_end = cls._to_datetime(stripe_subscription.trial_end)
        subscription.metadata = stripe_subscription.metadata
        subscription.save()

        cls.sync_subscription_items(subscription, stripe_subscription)
        cls.sync_user_plan(subscription)

    @staticmethod
    def sync_subscription_items(
        subscription: Subscription, stripe_subscription: StripeSubscription
    ):
        items = stripe_subscription["items"]
        subscription_items_ids = []

        for item in items:
            price = Price.objects.get(stripe_price_id=item.price.id)
            SubscriptionItem.objects.update_or_create(
                stripe_subscription_item_id=item.id,
                defaults={
                    "subscription": subscription,
                    "price": price,
                    "quantity": item.quantity,
                },
            )
            subscription_items_ids.append(item.id)

        SubscriptionItem.objects.filter(
            ~Q(stripe_subscription_item_id__in=subscription_items_ids),
            subscription=subscription,
        ).delete()

    @classmethod
    def sync_user_plan(cls, subscription: Subscription) -> None:
        user = subscription.customer.user
        if subscription.status in Subscription.ACTIVE_STATUSES:
            user.plan = cls.get_product(subscription).plan
        else:
            user.plan = PlanService.get_default_free_plan()
        user.save(update_fields=["plan"])

    @staticmethod
    def _to_datetime(timestamp: int | None) -> datetime | None:
        if timestamp is None:
            return None
        return datetime.fromtimestamp(timestamp, tz=UTC)
