from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from apps.tracker.api.v1.filters import AchievementFilterSet, CareerEventFilterSet
from apps.tracker.api.v1.schema import (
    achievement_document_schema,
    achievement_link_schema,
    achievement_schema,
    analytics_overview_schema,
    analytics_period_comparison_schema,
    analytics_portfolio_schema,
    analytics_skills_schema,
    analytics_timeline_schema,
    career_event_schema,
    report_schema,
)
from apps.tracker.api.v1.serializers import (
    AchievementDocumentSerializer,
    AchievementLinkSerializer,
    AchievementReorderSerializer,
    AchievementSerializer,
    CareerEventSerializer,
    OverviewAnalyticsSerializer,
    PeriodComparisonSerializer,
    PortfolioOverviewAnalyticsSerializer,
    ReportCreateSerializer,
    ReportSerializer,
    SkillTagAnalyticsSerializer,
    TimelineAnalyticsSerializer,
    UpdateAchievementDocumentSerializer,
)
from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    Report,
)
from apps.tracker.services import (
    AchievementReorderDTO,
    AchievementReorderService,
    TrackerAnalyticService,
)
from apps.tracker.tasks import generate_report_snapshot


@achievement_schema
class AchievementViewSet(ModelViewSet):
    filterset_class = AchievementFilterSet
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.request.user.tracker_achievements.all()

    def get_serializer_class(self):
        if self.action == "reorder":
            return AchievementReorderSerializer
        return AchievementSerializer

    @action(detail=False, methods=["post"], url_path="reorder")
    def reorder(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = AchievementReorderDTO(
            achievements=serializer.validated_data["ids"],
            user=request.user,
        )

        try:
            AchievementReorderService.reorder(dto)
        except ValueError:
            return Response(
                {"detail": "Some achievements not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)


@achievement_link_schema
class AchievementLinkViewSet(ModelViewSet):
    serializer_class = AchievementLinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return AchievementLink.objects.filter(
            achievement__user=self.request.user,
            achievement=self.kwargs["achievement_pk"],
        )

    def perform_create(self, serializer):
        achievement = get_object_or_404(Achievement, pk=self.kwargs["achievement_pk"])
        serializer.save(achievement=achievement)


@achievement_document_schema
class AchievementDocumentViewSet(ModelViewSet):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return AchievementDocument.objects.filter(
            achievement__user=self.request.user,
            achievement=self.kwargs["achievement_pk"],
        )

    def perform_create(self, serializer):
        achievement = get_object_or_404(Achievement, pk=self.kwargs["achievement_pk"])
        serializer.save(achievement=achievement)

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return UpdateAchievementDocumentSerializer
        return AchievementDocumentSerializer


@career_event_schema
class CareerEventViewSet(ModelViewSet):
    serializer_class = CareerEventSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = CareerEventFilterSet

    def get_queryset(self):
        return self.request.user.career_events.all()


class AnalyticsOverviewView(APIView):
    @analytics_overview_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        overview_data = TrackerAnalyticService.get_overview_analytics(user=user)
        serializer = OverviewAnalyticsSerializer(overview_data)
        return Response(serializer.data)


class AnalyticsSkillsView(APIView):
    @analytics_skills_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_skill_tags_analytics(user=user)
        serializer = SkillTagAnalyticsSerializer(data, many=True)
        return Response(serializer.data)


class AnalyticsTimelineView(APIView):
    @analytics_timeline_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_timeline_analytics(
            user=user,
            params=request.query_params,
        )
        serializer = TimelineAnalyticsSerializer(data)
        return Response(serializer.data)


class AnalyticsPortfolioView(APIView):
    @analytics_portfolio_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_portfolio_overview_analytics(
            user=user,
        )
        serializer = PortfolioOverviewAnalyticsSerializer(data)
        return Response(serializer.data)


class AnalyticsPeriodComparisonView(APIView):
    @analytics_period_comparison_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_period_comparison_analytics(
            user=user,
            params=request.query_params,
        )
        serializer = PeriodComparisonSerializer(data)
        return Response(serializer.data)


@report_schema
class ReportViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return ReportCreateSerializer
        return ReportSerializer

    def perform_create(self, serializer):
        report = serializer.save(status=Report.Status.GENERATING)
        generate_report_snapshot.delay(report_id=str(report.pk))
