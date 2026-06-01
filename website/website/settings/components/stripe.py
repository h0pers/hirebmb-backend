"""
Stripe payment configuration settings.
"""

from website.settings import env

STRIPE_SECRET_KEY = env.str("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = env.str("STRIPE_WEBHOOK_SECRET", default="")
STRIPE_DASHBOARD_BASE_URL = env.str(
    "STRIPE_DASHBOARD_BASE_URL", default="https://dashboard.stripe.com"
)
PAYMENTS_AUTO_CREATE_CUSTOMER_ON_SIGNUP = env.bool(
    "PAYMENTS_AUTO_CREATE_CUSTOMER_ON_SIGNUP", default=True
)
PAYMENTS_CHECKOUT_SUCCESS_URL_NAME = env.str(
    "PAYMENTS_CHECKOUT_SUCCESS_URL_NAME", default="tracker:billing"
)
PAYMENTS_CHECKOUT_CANCEL_URL_NAME = env.str(
    "PAYMENTS_CHECKOUT_CANCEL_URL_NAME", default="tracker:billing"
)
PAYMENTS_CUSTOMER_PORTAL_RETURN_URL_NAME = env.str(
    "PAYMENTS_CUSTOMER_PORTAL_RETURN_URL_NAME", default="tracker:billing"
)
STRIPE_WEBHOOK_EVENT_RETENTION_DAYS = env.int(
    "STRIPE_WEBHOOK_EVENT_RETENTION_DAYS", default=30
)

# django-money
DEFAULT_CURRENCY = "USD"
CURRENCIES = ("USD",)
# babel pattern: amount + symbol suffix, trailing zeros stripped (e.g. "9$", "9.99$")
MONEY_FORMAT = {
    "format": "#,##0.##¤",
    "currency_digits": False,
}
