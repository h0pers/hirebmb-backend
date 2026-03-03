from django.urls import path

from apps.payments.views import webhook

app_name = "payments"

urlpatterns = [
    path("webhook/", webhook, name="webhook"),
]
