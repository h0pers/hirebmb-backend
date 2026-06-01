"""
Django REST Framework and drf-spectacular settings.
"""

from website.settings import env

# Django Rest Framework configuration
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "apps.core.api.pagination.StandardPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "auth_kit.authentication.JWTCookieAuthentication",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "EXCEPTION_HANDLER": "apps.core.api.exception_handler.api_exception_handler",
    "PAGE_SIZE": 100,
    "DEFAULT_THROTTLE_RATES": {
        "ai_message": "120/hour",
        "cv_parse": "5/day",
    },
}

# drf-spectacular api documentation settings
SPECTACULAR_SETTINGS = {
    "TITLE": env.str("DOCS_TITLE", default="Your Project API"),
    "DESCRIPTION": env.str("DOCS_DESCRIPTION", default="Your project description"),
    "VERSION": env.str("DOCS_VERSION", default="1.0.0"),
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": "/api/v[0-9]",
}
