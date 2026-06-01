import asyncio

from adrf.views import APIView as AsyncAPIView
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from taggit.models import Tag

from apps.core.redis import get_async_redis_client
from apps.core.sse import (
    ServerSentEventRenderer,
    ServerSentEventResponse,
    sse_done,
    sse_error,
    sse_meta,
)
from apps.payments.services import QuotaService
from apps.tracker.api.permissions import (
    CanCreateAchievement,
    CanCreateCareerEvent,
    CanGenerateReport,
    CanImportCV,
    CanUploadDocuments,
    CanViewAnalyticsComparison,
    CanViewAnalyticsOverview,
    CanViewAnalyticsPortfolio,
    CanViewAnalyticsSkills,
    CanViewAnalyticsTimeline,
)
from apps.tracker.api.throttling import CVParseThrottle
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
    AchievementBatchResultSerializer,
    AchievementBatchSerializer,
    AchievementDocumentSerializer,
    AchievementLinkSerializer,
    AchievementReorderSerializer,
    AchievementSerializer,
    AchievementStatsSerializer,
    AchievementTagSerializer,
    CareerEventSerializer,
    CVImportResultSerializer,
    CVParseResultSerializer,
    CVUploadSerializer,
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
from apps.tracker.quotas import TrackerMetric
from apps.tracker.services import (
    BATCH_UPDATE_FIELDS,
    AchievementBatchDTO,
    AchievementBatchService,
    AchievementReorderDTO,
    AchievementReorderService,
    CVImportService,
    CVParseResultDTO,
    CVParserService,
    ReportSnapshotService,
    TrackerAnalyticService,
)
from apps.tracker.tasks import REPORT_CHANNEL, generate_report_snapshot
from apps.tracker.tracking import track_achievement_created, track_report_generated


@achievement_schema
class AchievementViewSet(ModelViewSet):
    filterset_class = AchievementFilterSet

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), CanCreateAchievement()]
        return [IsAuthenticated()]

    def get_queryset(self):
        if self.action == "tags":
            tag_ids = self.request.user.tracker_achievements.values("tags")
            return Tag.objects.filter(pk__in=tag_ids).order_by("name")
        if self.action == "stats":
            return self.request.user.tracker_achievements.all()
        return self.request.user.tracker_achievements.prefetch_related("tags")

    def get_serializer_class(self):
        if self.action == "reorder":
            return AchievementReorderSerializer
        if self.action == "batch":
            return AchievementBatchSerializer
        if self.action == "tags":
            return AchievementTagSerializer
        if self.action == "stats":
            return AchievementStatsSerializer
        return AchievementSerializer

    def perform_create(self, serializer):
        QuotaService.check_total(
            self.request.user,
            TrackerMetric.ACHIEVEMENTS,
            self.request.user.tracker_achievements.count(),
        )
        achievement = serializer.save()
        track_achievement_created(self.request.user, achievement)

    @action(detail=False, methods=["post"], url_path="batch")
    def batch(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        update_items = serializer.validated_data["update"]

        update_ids = [item["id"] for item in update_items]
        delete_ids = serializer.validated_data["delete"]

        all_ids = update_ids + delete_ids

        if all_ids:
            existing_count = self.get_queryset().filter(pk__in=all_ids).count()
            if existing_count != len(set(all_ids)):
                raise NotFound("Some achievements not found.")

        instances = {a.pk: a for a in self.get_queryset().filter(pk__in=update_ids)}
        achievements_to_update = []
        for item in update_items:
            achievement = instances[item["id"]]
            for field_name in BATCH_UPDATE_FIELDS:
                if field_name in item:
                    setattr(achievement, field_name, item[field_name])
            if "career_event" in item:
                achievement.career_event = item["career_event"]
            achievements_to_update.append(achievement)

        dto = AchievementBatchDTO(
            update=achievements_to_update,
            delete=delete_ids,
        )
        result = AchievementBatchService.apply(dto)

        result_serializer = AchievementBatchResultSerializer(
            result, context=self.get_serializer_context()
        )
        return Response(result_serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["get"],
        url_path="tags",
        filterset_class=None,
        pagination_class=None,
    )
    def tags(self, request):
        return self.list(request)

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
            raise NotFound("Some achievements not found.")

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=["get"],
        url_path="stats",
        pagination_class=None,
    )
    def stats(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        data = TrackerAnalyticService.get_achievement_stats(queryset)
        serializer = self.get_serializer(data)
        return Response(serializer.data)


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
    filterset_class = CareerEventFilterSet

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), CanCreateCareerEvent()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return self.request.user.career_events.all()

    def perform_create(self, serializer):
        QuotaService.check_total(
            self.request.user,
            TrackerMetric.CAREER_EVENTS,
            self.request.user.career_events.count(),
        )
        serializer.save()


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
        QuotaService.check_and_consume(self.request.user, TrackerMetric.REPORTS)
        report = serializer.save(status=Report.Status.GENERATING)
        track_report_generated(self.request.user)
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


class CVParseView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanImportCV]
    throttle_classes = [CVParseThrottle]
    parser_classes = [MultiPartParser]

    async def post(self, request):
        serializer = CVUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        file = serializer.validated_data["file"]
        file_bytes = file.read()
        result = await CVParserService.parse(file_bytes)
        return Response(CVParseResultSerializer(result).data)


class CVImportView(APIView):
    permission_classes = [IsAuthenticated, CanImportCV]

    def post(self, request):
        serializer = CVParseResultSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        QuotaService.check_and_consume(request.user, TrackerMetric.CV_IMPORTS)

        result = CVParseResultDTO.model_validate(serializer.validated_data)
        imported = CVImportService.import_cv(user=request.user, result=result)

        return Response(
            CVImportResultSerializer({"imported": imported}).data,
            status=status.HTTP_201_CREATED,
        )
