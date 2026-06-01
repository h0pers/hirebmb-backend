from django.urls import path

from . import views

app_name = "v1"

urlpatterns = [
    path("plans/", views.PlanListView.as_view(), name="plan-list"),
    path("quotas/", views.user_quotas, name="quotas"),
    path("checkout/", views.CheckoutView.as_view(), name="checkout-session"),
    path(
        "customer-portal/", views.CustomerPortalView.as_view(), name="customer-portal"
    ),
    path(
        "subscription/",
        views.CurrentSubscriptionView.as_view(),
        name="current-subscription",
    ),
    path(
        "subscription/cancel/",
        views.CancelSubscriptionView.as_view(),
        name="cancel-subscription",
    ),
    path(
        "subscription/renew/",
        views.RenewSubscriptionView.as_view(),
        name="renew-subscription",
    ),
    path(
        "subscription/switch/",
        views.SwitchSubscriptionView.as_view(),
        name="switch-subscription",
    ),
    path(
        "subscription/switch/preview/",
        views.SwitchSubscriptionPreviewView.as_view(),
        name="preview-switch-subscription",
    ),
]
