from django.urls import include, path

app_name = "api"

urlpatterns = [
    path("", include("apps.authentication.api")),
    path("", include("apps.tracker.api")),
    path("", include("apps.payments.api")),
    path("", include("apps.ai.api")),
]
