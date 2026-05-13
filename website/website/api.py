from django.urls import include, path

app_name = "api"

urlpatterns = [
    path("", include("apps.core.api.urls")),
    path("", include("apps.authentication.api.urls")),
    path("", include("apps.tracker.api.urls")),
    path("", include("apps.payments.api.urls")),
    path("", include("apps.ai.api.urls")),
]
