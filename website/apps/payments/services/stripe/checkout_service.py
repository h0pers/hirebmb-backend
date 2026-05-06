from dataclasses import dataclass

import stripe
from django.contrib.auth.models import AbstractUser
from stripe.checkout import Session

from apps.payments.models import Price, StripeCustomer


@dataclass(frozen=True)
class CheckoutData:
    user: AbstractUser
    price: Price
    stripe_customer: StripeCustomer
    success_url: str
    cancel_url: str
    allow_promotion_codes: bool = True


class StripeCheckoutService:
    @staticmethod
    def _is_trial_eligible(data: CheckoutData) -> bool:
        return (
            data.price.trial_period_days is not None
            and not data.stripe_customer.has_used_trial
        )

    @classmethod
    def create_subscription_checkout(cls, data: CheckoutData) -> Session:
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
            subscription_data={
                "trial_period_days": data.price.trial_period_days,
            }
            if cls._is_trial_eligible(data)
            else {},
        )
        return session
