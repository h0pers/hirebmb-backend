import logging
from collections.abc import Callable

from stripe import Event

from apps.payments.exceptions import WebhookError
from apps.payments.models import Subscription
from apps.payments.services.stripe.subscription_service import StripeSubscriptionService

from .base import EventHandler

logger = logging.getLogger(__name__)

EventHandlerMethod = Callable[[], None]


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

    def handle(self) -> None:
        handler = self._registry.get(self.event.type)

        if handler is None:
            logger.debug("Unhandled event type: %s", self.event.type)
            return

        handler()

    def _handle_subscription_created(self) -> None:
        """Create or sync a subscription from the Stripe webhook payload."""
        stripe_subscription_id = self.data.id
        StripeSubscriptionService.subscribe(self.data)
        logger.info("Subscription %s created", stripe_subscription_id)

    def _handle_subscription_event(self) -> None:
        """Sync subscription data from Stripe webhook payload."""
        stripe_subscription_id = self.data.id

        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription_id
            )
        except Subscription.DoesNotExist:
            raise WebhookError(
                f"Subscription {stripe_subscription_id} not found for event {self.event.type}"
            )

        StripeSubscriptionService.sync_subscription(subscription, self.data)
        logger.info(
            "Synced subscription %s for event %s",
            stripe_subscription_id,
            self.event.type,
        )
