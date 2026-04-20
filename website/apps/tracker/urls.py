from django.urls import path

from .views import spa_view

app_name = "tracker"

urlpatterns = [
    path("app/", spa_view, name="spa"),
    path("app/login", spa_view, name="login"),
    path("app/signup", spa_view, name="signup"),
    path("app/logout", spa_view, name="logout"),
    path("app/billing", spa_view, name="billing"),
    path("app/<path:path>", spa_view, name="spa-path"),
]
