from .base import PaymentError


class SubscriptionError(PaymentError):
    """Base for subscription-domain exceptions."""


class SubscriptionsNoItemsError(SubscriptionError):
    """Raised when a subscription unexpectedly has no items to operate on."""

    def __init__(self, subscription):
        self.subscription = subscription
        super().__init__(
            f"Subscription {subscription.stripe_subscription_id} has no items"
        )
