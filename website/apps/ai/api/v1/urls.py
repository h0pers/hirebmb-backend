from django.urls import path

from . import views

app_name = "v1"

urlpatterns = [
    path("generate/", views.PromotionGenerateView.as_view(), name="ai-generate"),
    path("rewrite/", views.PromotionRewriteView.as_view(), name="ai-rewrite"),
    path("chat/", views.PromotionChatView.as_view(), name="ai-chat"),
]
