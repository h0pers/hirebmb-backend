"""
Stripe payment configuration settings.
"""

from website.settings import env

STRIPE_SECRET_KEY = env.str("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = env.str("STRIPE_WEBHOOK_SECRET", default="")

# django-money
DEFAULT_CURRENCY = "USD"
CURRENCIES = ("USD",)
# babel pattern: amount + symbol suffix, trailing zeros stripped (e.g. "9$", "9.99$")
MONEY_FORMAT = {
    "format": "#,##0.##¤",
    "currency_digits": False,
}
