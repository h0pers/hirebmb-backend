from allauth.account.adapter import DefaultAccountAdapter
from auth_kit.app_settings import auth_kit_settings
from auth_kit.utils import build_frontend_url


class AccountAdapter(DefaultAccountAdapter):
    """Custom allauth account adapter."""

    def get_email_confirmation_url(self, request, emailconfirmation):
        """Build confirmation URL via drf-auth-kit frontend settings."""
        return build_frontend_url(
            auth_kit_settings.FRONTEND_BASE_URL,
            auth_kit_settings.REGISTER_EMAIL_CONFIRM_PATH,
            {"key": emailconfirmation.key},
        )
