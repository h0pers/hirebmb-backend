from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_nested.routers import NestedDefaultRouter

from apps.tracker import views

app_name = "tracker"


router = DefaultRouter()
router.register("achievements", views.AchievementViewSet, basename="achievements")

achievements_router = NestedDefaultRouter(router, "achievements", lookup="achievement")
achievements_router.register(
    "links", views.AchievementLinkViewSet, basename="achievement-links"
)
achievements_router.register(
    "documents", views.AchievementDocumentViewSet, basename="achievement-documents"
)

urlpatterns = [
    path(
        "analytics/",
        include(
            [
                path(
                    "overview/",
                    views.AnalyticsOverviewView.as_view(),
                    name="analytics-overview",
                ),
                path(
                    "skills/",
                    views.AnalyticsSkillsView.as_view(),
                    name="analytics-skills",
                ),
                path(
                    "timeline/",
                    views.AnalyticsTimelineView.as_view(),
                    name="analytics-timeline",
                ),
                path(
                    "portfolio/",
                    views.AnalyticsPortfolioView.as_view(),
                    name="analytics-portfolio",
                ),
                path(
                    "compare-periods/",
                    views.AnalyticsPeriodComparisonView.as_view(),
                    name="analytics-compare-periods",
                ),
            ]
        ),
    ),
]

urlpatterns += router.urls
urlpatterns += achievements_router.urls
