import asyncio

import posthog
from adrf.views import APIView as AsyncAPIView
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from apps.core.redis import get_async_redis_client
from apps.core.sse import (
    ServerSentEventRenderer,
    ServerSentEventResponse,
    sse_done,
    sse_error,
    sse_meta,
)
from apps.payments.api.v1.permissions import (
    AchievementQuotaPermission,
    CanGenerateReport,
    CanUploadDocuments,
    CanViewAnalyticsComparison,
    CanViewAnalyticsOverview,
    CanViewAnalyticsPortfolio,
    CanViewAnalyticsSkills,
    CanViewAnalyticsTimeline,
)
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
    ReportListSerializer,
    ReportSerializer,
    ReportUpdateSerializer,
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
    ReportSnapshotService,
    TrackerAnalyticService,
)
from apps.tracker.tasks import REPORT_CHANNEL, generate_report_snapshot


@achievement_schema
class AchievementViewSet(ModelViewSet):
    filterset_class = AchievementFilterSet

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), AchievementQuotaPermission()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return self.request.user.tracker_achievements.all()

    def get_serializer_class(self):
        if self.action == "reorder":
            return AchievementReorderSerializer
        return AchievementSerializer

    def perform_create(self, serializer):
        achievement = serializer.save()
        posthog.capture(
            "achievement_created",
            distinct_id=str(self.request.user.pk),
            properties={"type": achievement.type},
        )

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

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), CanUploadDocuments()]
        return [IsAuthenticated()]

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
    permission_classes = [IsAuthenticated, CanViewAnalyticsOverview]

    @analytics_overview_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        overview_data = TrackerAnalyticService.get_overview_analytics(user=user)
        serializer = OverviewAnalyticsSerializer(overview_data)
        return Response(serializer.data)


class AnalyticsSkillsView(APIView):
    permission_classes = [IsAuthenticated, CanViewAnalyticsSkills]

    @analytics_skills_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_skill_tags_analytics(user=user)
        serializer = SkillTagAnalyticsSerializer(data, many=True)
        return Response(serializer.data)


class AnalyticsTimelineView(APIView):
    permission_classes = [IsAuthenticated, CanViewAnalyticsTimeline]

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
    permission_classes = [IsAuthenticated, CanViewAnalyticsPortfolio]

    @analytics_portfolio_schema
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_portfolio_overview_analytics(
            user=user,
        )
        serializer = PortfolioOverviewAnalyticsSerializer(data)
        return Response(serializer.data)


class AnalyticsPeriodComparisonView(APIView):
    permission_classes = [IsAuthenticated, CanViewAnalyticsComparison]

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
class ReportViewSet(ModelViewSet):
    def get_permissions(self):
        if self.action in ("create", "regenerate"):
            return [IsAuthenticated(), CanGenerateReport()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return Report.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "list":
            return ReportListSerializer
        if self.action == "create":
            return ReportCreateSerializer
        if self.action in ("update", "partial_update"):
            return ReportUpdateSerializer
        return ReportSerializer

    def perform_create(self, serializer):
        report = serializer.save(status=Report.Status.GENERATING)
        posthog.capture("report_generated", distinct_id=str(self.request.user.pk))
        generate_report_snapshot.delay(report_id=str(report.pk))

    @action(detail=True, methods=["post"], url_path="regenerate")
    def regenerate(self, request, pk=None):
        report = self.get_object()
        ReportSnapshotService.mark_generating(report)
        generate_report_snapshot.delay(report_id=str(report.pk))
        serializer = ReportListSerializer(report)
        return Response(serializer.data, status=status.HTTP_202_ACCEPTED)


class ReportStreamView(AsyncAPIView):
    """SSE stream that resolves when a report leaves 'generating' status.

    Subscribes to a Redis Pub/Sub channel published by the Celery task.
    Emits one ``meta`` event with ``id`` and ``status`` then closes.
    The client should refetch the full report from the REST endpoint on receipt.

    If the report is already settled on connect, the event is emitted
    immediately without opening a Redis subscription.
    """

    permission_classes = [IsAuthenticated, CanGenerateReport]
    renderer_classes = [ServerSentEventRenderer]

    async def get(self, request, pk):
        async def stream():
            report = await Report.objects.filter(user=request.user, pk=pk).afirst()

            if report is None:
                yield sse_error("Report not found.")
                yield sse_done()
                return

            if report.status != Report.Status.GENERATING:
                yield sse_meta(id=str(report.pk), status=report.status)
                yield sse_done()
                return

            # Wait for the Celery task to publish on the report's channel
            async with get_async_redis_client() as redis:
                async with redis.pubsub() as pubsub:
                    await pubsub.subscribe(REPORT_CHANNEL.format(report_id=str(pk)))
                    try:
                        async with asyncio.timeout(120):
                            async for message in pubsub.listen():
                                if message["type"] == "message":
                                    break
                    except TimeoutError:
                        pass

            # Re-fetch the final status and notify the client
            report = await Report.objects.filter(user=request.user, pk=pk).afirst()
            if report:
                yield sse_meta(id=str(report.pk), status=report.status)
            yield sse_done()

        return ServerSentEventResponse(stream())
