import json

import stripe
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from stripe import SignatureVerificationError

from .exceptions import WebhookError
from .handlers import StripeWebhookHandler


@csrf_exempt
@transaction.atomic
def webhook(request):
    payload = request.body
    sig_header = request.headers.get("stripe-signature")

    try:
        stripe.Event.construct_from(json.loads(payload), stripe.api_key)
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, SignatureVerificationError):
        # Invalid payload
        return HttpResponse(status=status.HTTP_400_BAD_REQUEST)

    try:
        stripe_handler = StripeWebhookHandler(event)
        stripe_handler.handle()
    except WebhookError as e:
        data = e.get_full_details()
        return JsonResponse(data, status=e.status_code)

    return HttpResponse(status=status.HTTP_200_OK)
