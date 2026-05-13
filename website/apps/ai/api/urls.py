from django.urls import include, path

app_name = "ai"

urlpatterns = [
    path("v1/ai/", include("apps.ai.api.v1.urls")),
]
