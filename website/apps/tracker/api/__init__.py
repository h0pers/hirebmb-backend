from django.urls import include, path

app_name = "tracker"

urlpatterns = [
    path("v1/tracker/", include("apps.tracker.api.v1.urls")),
]
