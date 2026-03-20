from website.settings import env

SIMPLE_JWT = {}


# Google OAuth (django-allauth socialaccount)
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": env.str("GOOGLE_CLIENT_ID", default=""),
            "secret": env.str("GOOGLE_CLIENT_SECRET", default=""),
        },
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}

# auth_kit social auth settings
AUTH_KIT = {
    "SOCIAL_LOGIN_AUTH_TYPE": "code",
}
