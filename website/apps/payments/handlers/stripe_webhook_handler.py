import logging
from collections.abc import Callable

import stripe
from stripe import Event

from apps.payments.models import Product, Subscription
from apps.payments.services.stripe.price_service import StripePriceService
from apps.payments.services.stripe.product_service import StripeProductService
from apps.payments.services.stripe.subscription_service import StripeSubscriptionService

from .base import EventHandler

logger = logging.getLogger(__name__)

EventHandlerMethod = Callable[[], None]


class StripeWebhookHandler(EventHandler):
    """
    Handles Stripe webhook events.

    Refetch pattern: each handler retrieves the resource fresh from the Stripe API
    before syncing. The webhook payload reflects state at event-creation time and
    can be stale by the time we process it. Refetching guarantees we sync the
    current, authoritative state and removes any dependency on event-delivery order.
    Exception: *.deleted events on Product/Price hard-delete the local row using
    the payload id; the resource is gone from Stripe so no refetch is possible.
    """

    def __init__(self, event: Event) -> None:
        self.event = event
        self.data = event.data.object
        self._registry: dict[str, EventHandlerMethod] = {
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_event,
            "customer.subscription.deleted": self._handle_subscription_event,
            "product.created": self._handle_product_event,
            "product.updated": self._handle_product_event,
            "product.deleted": self._handle_product_deleted,
            "price.created": self._handle_price_event,
            "price.updated": self._handle_price_event,
            "price.deleted": self._handle_price_deleted,
        }

    def handle(self) -> None:
        handler = self._registry.get(self.event.type)

        if handler is None:
            logger.debug("Unhandled event type: %s", self.event.type)
            return

        handler()

    def _handle_subscription_created(self) -> None:
        """Create the subscription from Stripe's current state."""
        fresh = stripe.Subscription.retrieve(self.data.id)
        StripeSubscriptionService.subscribe(fresh)
        logger.info("Subscription %s created", fresh.id)

    def _handle_subscription_event(self) -> None:
        """Sync subscription from Stripe's current state; backfill if missing."""
        fresh = stripe.Subscription.retrieve(self.data.id)
        try:
            subscription = Subscription.objects.get(stripe_subscription_id=fresh.id)
        except Subscription.DoesNotExist:
            logger.info(
                "Subscription %s missing for event %s; backfilling",
                fresh.id,
                self.event.type,
            )
            StripeSubscriptionService.backfill(fresh)
        else:
            StripeSubscriptionService.sync_subscription(subscription, fresh)

        logger.info("Synced subscription %s for event %s", fresh.id, self.event.type)

    def _handle_product_event(self) -> None:
        """Sync product from Stripe's current state."""
        fresh = stripe.Product.retrieve(self.data.id)
        StripeProductService.sync_from_stripe(fresh)
        logger.info("Synced product %s for event %s", fresh.id, self.event.type)

    def _handle_product_deleted(self) -> None:
        """Hard delete local Product matching the deleted Stripe product id."""
        deleted = StripeProductService.delete_by_stripe_id(self.data.id)
        logger.info("Deleted %d product row(s) for stripe id %s", deleted, self.data.id)

    def _handle_price_event(self) -> None:
        """Sync price; backfill parent product if missing."""
        fresh = stripe.Price.retrieve(self.data.id)

        try:
            StripePriceService.sync_from_stripe(fresh)
        except Product.DoesNotExist:
            logger.info(
                "Product %s missing for price %s; backfilling",
                fresh.product,
                fresh.id,
            )
            stripe_product = stripe.Product.retrieve(fresh.product)
            StripeProductService.sync_from_stripe(stripe_product)
            StripePriceService.sync_from_stripe(fresh)

        logger.info("Synced price %s for event %s", fresh.id, self.event.type)

    def _handle_price_deleted(self) -> None:
        """Hard delete local Price matching the deleted Stripe price id."""
        deleted = StripePriceService.delete_by_stripe_id(self.data.id)
        logger.info("Deleted %d price row(s) for stripe id %s", deleted, self.data.id)
