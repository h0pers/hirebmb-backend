from django.urls import path

from . import views

app_name = "v1"

urlpatterns = [
    path("email/change/", views.ChangeEmailAddressView.as_view(), name="email-change"),
    path(
        "email/<int:pk>/cancel/",
        views.CancelEmailChangeView.as_view(),
        name="email-cancel",
    ),
]
