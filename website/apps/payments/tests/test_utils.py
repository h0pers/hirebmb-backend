from django.test import override_settings

from apps.payments.utils import stripe_dashboard_url


class TestStripeDashboardUrl:
    @override_settings(
        STRIPE_SECRET_KEY="sk_test_abc",
        STRIPE_DASHBOARD_BASE_URL="https://dashboard.stripe.com/",
    )
    def test_test_key_inserts_test_prefix(self):
        assert (
            stripe_dashboard_url("/products/prod_1")
            == "https://dashboard.stripe.com/test/products/prod_1"
        )

    @override_settings(
        STRIPE_SECRET_KEY="sk_live_abc",
        STRIPE_DASHBOARD_BASE_URL="https://dashboard.stripe.com/",
    )
    def test_live_key_omits_prefix(self):
        assert (
            stripe_dashboard_url("/products/prod_1")
            == "https://dashboard.stripe.com/products/prod_1"
        )
