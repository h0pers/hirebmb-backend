from datetime import UTC, datetime

import stripe
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Q
from stripe import Invoice as StripeInvoice
from stripe import Subscription as StripeSubscription

from apps.payments.models import Price, StripeCustomer, Subscription, SubscriptionItem


class StripeSubscriptionService:
    @classmethod
    def cancel_subscription(cls, subscription: Subscription):
        stripe_subscription_id = subscription.stripe_subscription_id
        stripe_subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=True,
        )
        cls.sync_subscription(subscription, stripe_subscription)

    @classmethod
    def switch_subscription(cls, subscription: Subscription, price: Price):
        stripe_subscription_id = subscription.stripe_subscription_id
        new_stripe_price_id = price.stripe_price_id
        item = subscription.items.first()
        stripe_subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            expand=["latest_invoice.confirmation_secret"],
            items=[
                {
                    "id": item.stripe_subscription_item_id,
                    "price": new_stripe_price_id,
                }
            ],
            proration_behavior="always_invoice",
            payment_behavior="pending_if_incomplete",
        )
        cls.sync_subscription(subscription, stripe_subscription)
        return stripe_subscription

    @staticmethod
    def preview_subscription_switch(
        subscription: Subscription, price: Price
    ) -> StripeInvoice:
        stripe_subscription_id = subscription.stripe_subscription_id
        stripe_customer_id = subscription.customer.stripe_customer_id
        new_stripe_price_id = price.stripe_price_id
        item = subscription.items.first()
        stripe_subscription_item_id = item.stripe_subscription_item_id
        return stripe.Invoice.create_preview(
            customer=stripe_customer_id,
            subscription=stripe_subscription_id,
            subscription_details={
                "items": [
                    {
                        "id": stripe_subscription_item_id,
                        "price": new_stripe_price_id,
                    }
                ],
                "proration_behavior": "always_invoice",
            },
        )

    @classmethod
    def renew_subscription(cls, subscription: Subscription):
        stripe_subscription_id = subscription.stripe_subscription_id
        stripe_subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=False,
        )
        cls.sync_subscription(subscription, stripe_subscription)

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
        subscription.current_period_start = cls._to_datetime(
            stripe_subscription.start_date
        )
        subscription.current_period_end = cls._to_datetime(stripe_subscription.ended_at)
        subscription.canceled_at = cls._to_datetime(stripe_subscription.canceled_at)
        subscription.trial_start = cls._to_datetime(stripe_subscription.trial_start)
        subscription.trial_end = cls._to_datetime(stripe_subscription.trial_end)
        subscription.metadata = stripe_subscription.metadata
        subscription.save()

        # In any case, if item was deleted also remove from db
        cls.sync_subscription_items(subscription, stripe_subscription)

        # Add or remove user groups, depending on subscription
        cls.sync_user_groups_for_subscription(subscription)

    @staticmethod
    def sync_subscription_items(
        subscription: Subscription, stripe_subscription: StripeSubscription
    ):
        items = stripe_subscription["items"]["data"]
        subscription_items_ids = []

        for item in items:
            stripe_item_id = item.id
            stripe_price_id = item.price.id
            quantity = item.quantity

            price = Price.objects.get(stripe_price_id=stripe_price_id)

            SubscriptionItem.objects.update_or_create(
                stripe_subscription_item_id=stripe_item_id,
                defaults={
                    "subscription": subscription,
                    "price": price,
                    "quantity": quantity,
                },
            )
            subscription_items_ids.append(stripe_item_id)

        # In any case, if item was deleted also remove from db
        SubscriptionItem.objects.filter(
            ~Q(stripe_subscription_item_id__in=subscription_items_ids),
            subscription=subscription,
        ).delete()

    @staticmethod
    def sync_user_groups_for_subscription(subscription: Subscription):
        user = subscription.customer.user

        subscription_groups = Group.objects.filter(
            price__subscription_items__subscription=subscription,
        ).distinct()

        if subscription.status == Subscription.Status.ACTIVE:
            user.groups.add(*subscription_groups)
        else:
            user.groups.remove(*subscription_groups)

    @staticmethod
    def _to_datetime(timestamp: int | None) -> datetime | None:
        if not timestamp:
            return None
        return datetime.fromtimestamp(timestamp, tz=UTC)
