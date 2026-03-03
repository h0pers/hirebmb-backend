from django.urls import include, path

app_name = "payments"

urlpatterns = [
    path("v1/payments/", include("apps.payments.api.v1.urls")),
]
