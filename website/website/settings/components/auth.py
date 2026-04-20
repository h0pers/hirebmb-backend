from website.settings import env

SIMPLE_JWT = {}

ACCOUNT_EMAIL_VERIFICATION = "mandatory"
# Email change via verification flow
ACCOUNT_CHANGE_EMAIL = True
ACCOUNT_ADAPTER = "apps.authentication.adapter.AccountAdapter"

# Google OAuth (django-allauth socialaccount)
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

# auth_kit social auth settings
AUTH_KIT = {
    "SOCIAL_LOGIN_CALLBACK_BASE_URL": env.str("GOOGLE_OAUTH_CALLBACK_BASE_URL"),
    "SOCIAL_CONNECT_CALLBACK_BASE_URL": env.str("GOOGLE_OAUTH_CALLBACK_BASE_URL"),
    "USER_SERIALIZER": "apps.authentication.api.v1.serializers.UserSerializer",
    "FRONTEND_BASE_URL": env.str("FRONTEND_BASE_URL"),
    "PASSWORD_RESET_CONFIRM_PATH": env.str("PASSWORD_RESET_CONFIRM_PATH"),
    "REGISTER_EMAIL_CONFIRM_PATH": env.str("REGISTER_EMAIL_CONFIRM_PATH"),
}
