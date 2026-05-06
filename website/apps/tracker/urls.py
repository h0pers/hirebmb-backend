from django.urls import path

from .views import spa_view

app_name = "tracker"

urlpatterns = [
    path("", spa_view, name="spa"),
    path("login", spa_view, name="login"),
    path("signup", spa_view, name="signup"),
    path("logout", spa_view, name="logout"),
    path("password-reset/confirm", spa_view, name="password-reset-confirm"),
    path("auth/verify-email", spa_view, name="verify-email"),
    path("billing", spa_view, name="billing"),
    path("<path:path>", spa_view, name="spa-path"),
]
