from datetime import timedelta
from urllib.parse import urljoin

from django.urls import reverse_lazy

from website.settings import env

AUTH_USER_MODEL = "authentication.CustomUser"

ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_CHANGE_EMAIL = True
ACCOUNT_ADAPTER = "apps.authentication.adapter.AccountAdapter"

SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
        "OAUTH_PKCE_ENABLED": True,
        "APP": {
            "client_id": env.str("GOOGLE_CLIENT_ID", default=""),
            "secret": env.str("GOOGLE_CLIENT_SECRET", default=""),
        },
    }
}

OAUTH_CALLBACK_BASE_URL = urljoin(FRONTEND_BASE_URL, "app/auth/callback")

AUTH_KIT = {
    "FRONTEND_BASE_URL": FRONTEND_BASE_URL,
    "USER_SERIALIZER": "apps.authentication.api.v1.serializers.UserSerializer",
    "SOCIAL_LOGIN_CALLBACK_BASE_URL": OAUTH_CALLBACK_BASE_URL,
    "SOCIAL_CONNECT_CALLBACK_BASE_URL": OAUTH_CALLBACK_BASE_URL,
    "PASSWORD_RESET_CONFIRM_PATH": reverse_lazy("tracker:password-reset-confirm"),
    "REGISTER_EMAIL_CONFIRM_PATH": reverse_lazy("tracker:verify-email"),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}
