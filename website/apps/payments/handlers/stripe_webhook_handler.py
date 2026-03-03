import logging
from collections.abc import Callable

from stripe import Event

from apps.payments.models import Subscription
from apps.payments.services.stripe.subscription_service import StripeSubscriptionService

logger = logging.getLogger(__name__)

# Type alias for event handler methods
EventHandlerMethod = Callable[[], bool]


class StripeWebhookHandler:
    """
    Handles Stripe webhook events.

    This class satisfies the EventHandler protocol without explicit inheritance,
    demonstrating structural subtyping (duck typing with type safety).
    """

    # Class-level registry mapping event types to handler method names.
    # This separates configuration from logic and makes it easy to extend.
    EVENT_HANDLER_REGISTRY: dict[str, str] = {
        "customer.subscription.created": "_handle_subscription_event",
        "customer.subscription.updated": "_handle_subscription_event",
        "customer.subscription.deleted": "_handle_subscription_event",
    }

    def __init__(self, event: Event) -> None:
        self.event = event
        self.data = event.data.object

    def handle(self) -> bool:
        """
        Route the event to the appropriate handler.

        Returns:
            True if handled successfully, False if unhandled or failed.
        """
        handler_name = self.EVENT_HANDLER_REGISTRY.get(self.event.type)

        if handler_name is None:
            logger.debug("Unhandled event type: %s", self.event.type)
            return False

        handler: EventHandlerMethod = getattr(self, handler_name)
        return handler()

    def _handle_subscription_event(self) -> bool:
        """Sync subscription data from Stripe webhook payload."""
        stripe_subscription_id = self.data.id

        try:
            subscription = Subscription.objects.get(
                stripe_subscription_id=stripe_subscription_id
            )
        except Subscription.DoesNotExist:
            logger.warning("Subscription not found: %s", stripe_subscription_id)
            return False

        StripeSubscriptionService.sync_subscription(subscription, self.data)
        logger.info(
            "Synced subscription %s for event %s",
            stripe_subscription_id,
            self.event.type,
        )
        return True
