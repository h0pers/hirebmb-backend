import logging

import stripe
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from stripe import SignatureVerificationError

from .handlers import EventHandler, StripeWebhookHandler
from .services import StripeWebhookEventService

logger = logging.getLogger(__name__)


@csrf_exempt
def webhook(request):
    payload = request.body
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, SignatureVerificationError):
        logger.warning("Invalid Stripe webhook signature or payload")
        return HttpResponse(status=status.HTTP_400_BAD_REQUEST)

    try:
        event_log = StripeWebhookEventService.record(event)
    except IntegrityError:
        logger.info("Duplicate webhook event %s (%s); skipping", event.id, event.type)
        return HttpResponse(status=status.HTTP_200_OK)

    handler: EventHandler = StripeWebhookHandler(event)
    with transaction.atomic():
        handler.handle()

    StripeWebhookEventService.mark_processed(event_log)

    return HttpResponse(status=status.HTTP_200_OK)
