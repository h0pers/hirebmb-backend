import stripe
from django.apps import AppConfig
from django.conf import settings


class PaymentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payments"

    def ready(self):
        stripe.api_key = settings.STRIPE_SECRET_KEY
        from apps.payments import signals

        if getattr(settings, "PAYMENTS_AUTO_CREATE_CUSTOMER_ON_SIGNUP", True):
            signals.connect_signup_signal()
