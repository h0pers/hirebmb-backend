from website.settings import env

GOOGLE_ANALYTICS_ID = env.str("GOOGLE_ANALYTICS_ID", default="")

POSTHOG_API_KEY = env.str("POSTHOG_API_KEY", default="")
POSTHOG_HOST = env.str("POSTHOG_HOST", default="https://eu.i.posthog.com")

LOOPS_API_KEY = env.str("LOOPS_API_KEY", default="")

SENTRY_DSN = env.str("SENTRY_DSN", default="")
SENTRY_TRACES_SAMPLE_RATE = env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.1)

# Appends to MIDDLEWARE defined in base.py.
if POSTHOG_API_KEY:
    MIDDLEWARE = [*MIDDLEWARE, "posthog.integrations.django.PosthogContextMiddleware"]
