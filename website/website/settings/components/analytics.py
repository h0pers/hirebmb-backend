from website.settings import env

GOOGLE_ANALYTICS_ID = env.str("GOOGLE_ANALYTICS_ID", default="")

POSTHOG_API_KEY = env.str("POSTHOG_API_KEY", default="")
POSTHOG_HOST = env.str("POSTHOG_HOST", default="https://eu.i.posthog.com")

if POSTHOG_API_KEY:
    MIDDLEWARE = [*MIDDLEWARE, "posthog.integrations.django.PosthogContextMiddleware"]
