from adrf.routers import DefaultRouter

from . import views

app_name = "v1"

router = DefaultRouter()
router.register("chats", views.ChatViewSet, basename="chat")

urlpatterns = []

urlpatterns += router.urls
