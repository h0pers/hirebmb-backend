from adrf.routers import DefaultRouter
from django.urls import path

from . import views

app_name = "v1"

router = DefaultRouter()
router.register("chats", views.ChatViewSet, basename="chat")

urlpatterns = [
    path(
        "chats/<uuid:chat_pk>/messages/<int:message_pk>/retry/",
        views.MessageRetryView.as_view(),
        name="message-retry",
    ),
    path(
        "chats/<uuid:chat_pk>/messages/<int:message_pk>/edit/",
        views.MessageEditView.as_view(),
        name="message-edit",
    ),
    path(
        "chats/<uuid:chat_pk>/messages/<int:message_pk>/activate/",
        views.MessageActivateView.as_view(),
        name="message-activate",
    ),
]

urlpatterns += router.urls
