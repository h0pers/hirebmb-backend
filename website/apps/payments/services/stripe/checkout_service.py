from dataclasses import dataclass

import stripe
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from stripe.checkout import Session

from apps.payments.services.stripe.customer_service import StripeCustomerService


@dataclass(frozen=True)
class CheckoutData:
    user: AbstractUser
    price_id: str
    allow_promotion_codes: bool = True
    success_url: str = settings.STRIPE_CHECKOUT_SUCCESS_URL
    cancel_url: str = settings.STRIPE_CHECKOUT_CANCEL_URL


class StripeCheckoutService:
    @staticmethod
    def create_subscription_checkout(data: CheckoutData) -> Session:
        stripe_customer, _ = StripeCustomerService.get_or_create_customer(data.user)
        stripe_customer_id = stripe_customer.stripe_customer_id
        client_reference_id = str(data.user.pk)

        session = stripe.checkout.Session.create(
            mode="subscription",
            customer=stripe_customer_id,
            client_reference_id=client_reference_id,
            line_items=[
                {
                    "price": data.price_id,
                    "quantity": 1,
                }
            ],
            allow_promotion_codes=data.allow_promotion_codes,
            success_url=data.success_url,
            cancel_url=data.cancel_url,
        )
        return session
