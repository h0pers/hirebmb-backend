from datetime import UTC, datetime

import stripe
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Q
from stripe import Invoice as StripeInvoice
from stripe import Subscription as StripeSubscription

from apps.core.tracking import EventName, TrackingData, TrackingService
from apps.payments.exceptions import SubscriptionError
from apps.payments.models import Price, StripeCustomer, Subscription, SubscriptionItem
from apps.payments.services.stripe.customer_service import StripeCustomerService


class SubscriptionTrackingData(TrackingData):
    subscription_name: str
    subscription_status: str
    subscription_price_label: str
    subscription_period_end: datetime | None

    @classmethod
    def from_subscription(
        cls, subscription: "Subscription"
    ) -> "SubscriptionTrackingData":
        item = subscription.items.select_related("price__product").first()
        return cls(
            subscription_name=str(item.price.product),
            subscription_status=subscription.get_status_display(),
            subscription_price_label=str(item.price.amount),
            subscription_period_end=subscription.current_period_end,
        )


class StripeSubscriptionService:
    @classmethod
    @transaction.atomic
    def subscribe(cls, stripe_subscription: StripeSubscription) -> Subscription:
        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription.id
            )
        except Subscription.DoesNotExist:
            subscription = Subscription(stripe_subscription_id=stripe_subscription.id)
        cls.sync_subscription(subscription, stripe_subscription)
        if stripe_subscription.status == "trialing":
            StripeCustomerService.mark_trial_used(subscription.customer.user)
        user = subscription.customer.user
        tracking = SubscriptionTrackingData.from_subscription(subscription)
        TrackingService.track(
            name=EventName.SUBSCRIPTION_STARTED,
            user_id=str(user.pk),
            email=user.email,
            properties=tracking,
        )
        TrackingService.identify(
            user_id=str(user.pk),
            email=user.email,
            traits=tracking,
        )
        return subscription

    @classmethod
    def cancel_subscription(cls, subscription: Subscription):
        stripe_subscription = stripe.Subscription.modify(
            subscription.stripe_subscription_id,
            cancel_at_period_end=True,
        )
        cls.sync_subscription(subscription, stripe_subscription)
        user = subscription.customer.user
        tracking = SubscriptionTrackingData.from_subscription(subscription)
        TrackingService.track(
            name=EventName.SUBSCRIPTION_CANCELLED,
            user_id=str(user.pk),
            email=user.email,
            properties=tracking,
        )
        TrackingService.identify(
            user_id=str(user.pk),
            email=user.email,
            traits=tracking,
        )

    @classmethod
    def switch_subscription(
        cls, subscription: Subscription, price: Price
    ) -> str | None:
        """Switch to a different price and return the client_secret for 3DS if required."""
        item = subscription.items.first()
        if item is None:
            raise SubscriptionError("Subscription has no items")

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
        user = subscription.customer.user
        tracking = SubscriptionTrackingData.from_subscription(subscription)
        TrackingService.track(
            name=EventName.SUBSCRIPTION_SWITCHED,
            user_id=str(user.pk),
            email=user.email,
            properties={"new_price_id": price.stripe_price_id},
        )
        TrackingService.identify(
            user_id=str(user.pk),
            email=user.email,
            traits=tracking,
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
            raise SubscriptionError("Subscription has no items")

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
        user = subscription.customer.user
        tracking = SubscriptionTrackingData.from_subscription(subscription)
        TrackingService.track(
            name=EventName.SUBSCRIPTION_RENEWED,
            user_id=str(user.pk),
            email=user.email,
            properties=tracking,
        )
        TrackingService.identify(
            user_id=str(user.pk),
            email=user.email,
            traits=tracking,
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
        cls.sync_user_groups_for_subscription(subscription)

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
        if timestamp is None:
            return None
        return datetime.fromtimestamp(timestamp, tz=UTC)
