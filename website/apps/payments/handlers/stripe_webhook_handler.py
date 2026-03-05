import logging
from collections.abc import Callable

from stripe import Event

from apps.payments.models import Subscription
from apps.payments.services.stripe.subscription_service import StripeSubscriptionService

from .base import EventHandler

logger = logging.getLogger(__name__)

EventHandlerMethod = Callable[[], bool]


class StripeWebhookHandler(EventHandler):
    """Handles Stripe webhook events."""

    def __init__(self, event: Event) -> None:
        self.event = event
        self.data = event.data.object
        self._registry: dict[str, EventHandlerMethod] = {
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_event,
            "customer.subscription.deleted": self._handle_subscription_event,
        }

    def handle(self) -> bool:
        handler = self._registry.get(self.event.type)

        if handler is None:
            logger.debug("Unhandled event type: %s", self.event.type)
            return False

        return handler()

    def _handle_subscription_created(self) -> bool:
        """
        Sync subscription on creation.

        The subscription may not exist in the DB yet if the webhook arrives
        before the checkout flow persists it - log at debug, not warning.
        """
        stripe_subscription_id = self.data.id

        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription_id
            )
        except Subscription.DoesNotExist:
            logger.debug(
                "Subscription %s not found on created event - may not be persisted yet",
                stripe_subscription_id,
            )
            return False

        StripeSubscriptionService.sync_subscription(subscription, self.data)
        logger.info("Synced subscription %s (created)", stripe_subscription_id)
        return True

    def _handle_subscription_event(self) -> bool:
        """Sync subscription data from Stripe webhook payload."""
        stripe_subscription_id = self.data.id

        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription_id
            )
        except Subscription.DoesNotExist:
            logger.warning(
                "Subscription %s not found for event %s",
                stripe_subscription_id,
                self.event.type,
            )
            return False

        StripeSubscriptionService.sync_subscription(subscription, self.data)
        logger.info(
            "Synced subscription %s for event %s",
            stripe_subscription_id,
            self.event.type,
        )
        return True
