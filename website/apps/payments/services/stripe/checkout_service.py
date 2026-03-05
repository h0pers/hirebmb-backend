from dataclasses import dataclass, field

import stripe
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from stripe.checkout import Session

from apps.payments.models import Price, StripeCustomer


@dataclass(frozen=True)
class CheckoutData:
    user: AbstractUser
    price: Price
    stripe_customer: StripeCustomer
    allow_promotion_codes: bool = True
    success_url: str = field(
        default_factory=lambda: settings.STRIPE_CHECKOUT_SUCCESS_URL
    )
    cancel_url: str = field(default_factory=lambda: settings.STRIPE_CHECKOUT_CANCEL_URL)


class StripeCheckoutService:
    @staticmethod
    def create_subscription_checkout(data: CheckoutData) -> Session:
        session = stripe.checkout.Session.create(
            mode="subscription",
            customer=data.stripe_customer.stripe_customer_id,
            client_reference_id=str(data.user.pk),
            line_items=[
                {
                    "price": data.price.stripe_price_id,
                    "quantity": 1,
                }
            ],
            allow_promotion_codes=data.allow_promotion_codes,
            success_url=data.success_url,
            cancel_url=data.cancel_url,
        )
        return session
