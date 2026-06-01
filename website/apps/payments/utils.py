from urllib.parse import urljoin

from django.conf import settings


def stripe_dashboard_url(path: str) -> str:
    """Build a Stripe dashboard URL, inserting /test for sk_test_* keys."""
    prefix = "/test" if settings.STRIPE_SECRET_KEY.startswith("sk_test_") else ""
    return urljoin(settings.STRIPE_DASHBOARD_BASE_URL, f"{prefix}{path}")
