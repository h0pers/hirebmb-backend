import asyncio
import json

import posthog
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
from apps.payments.api.v1.permissions import (
    AchievementQuotaPermission,
    CanGenerateReport,
    CanParseCV,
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
from apps.tracker.api.v1.throttles import CVParseThrottle
from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    Report,
)
from apps.tracker.services import (
    BATCH_UPDATE_FIELDS,
    AchievementBatchDTO,
    AchievementBatchService,
    AchievementReorderDTO,
    AchievementReorderService,
    CVImportService,
    CVParseResultDTO,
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
        achievement = serializer.save()
        posthog.capture(
            "achievement_created",
            distinct_id=str(self.request.user.pk),
            properties={"type": achievement.type},
        )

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


class CVParseView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanParseCV]
    throttle_classes = [CVParseThrottle]
    parser_classes = [MultiPartParser]

    async def post(self, request):
        serializer = CVUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # file = serializer.validated_data["file"]
        # file_bytes = file.read()
        # result = await CVParserService().parse(file_bytes)
        await asyncio.sleep(7)
        return Response(
            json.loads(
                '{"career_events":[{"title":"Bachelor of Science (Honours) in Software Development","organization":"Cork Institute of Technology","type":"education","start_date":"2010-09","end_date":null,"achievements":[{"name":"Overall 3rd Year Result: 2H1","description":"Achieved a Second Class Honours Grade 1 result in the third year of the BSc Software Development programme.","type":"milestone","status":"completed","tags":["academic performance"],"completion_date":null},{"name":"Software Group Project – Grocery Store Website (90%)","description":"Created an online website for a grocery store, along with supporting software to maintain the site and generate reports based on customer profiles and key product performers. Specifically responsible for building the website, PHP scripting, and mail server configuration. Developed using Java (NetBeans), PHP, JavaScript, CSS, and HTML. Presented the final project to the lecturer and class group.","type":"project","status":"completed","tags":["Java","PHP","JavaScript","CSS","HTML","NetBeans","web development","mail server"],"completion_date":null},{"name":"Java Game Application (Second Year)","description":"Built a new game in second year using the Java Micro Edition language and the NetBeans development platform.","type":"project","status":"completed","tags":["Java ME","NetBeans","game development","mobile development"],"completion_date":null},{"name":"Server-Side E-Commerce Integration","description":"Expanded a breadboard prototype for an online shopping website and integrated it with the finished site. Used PHP to send dynamically generated PDF order confirmation emails. Implemented session and cookie-based order tracking.","type":"project","status":"completed","tags":["PHP","e-commerce","PDF generation","sessions","cookies","server-side development"],"completion_date":null},{"name":"SQL Scripting for Customer & Order Tracking","description":"Wrote SQL scripts to track customer login details, customer orders, product sales, and payment details. Scripts handled real-time stock updates when orders were placed.","type":"project","status":"completed","tags":["SQL","database","scripting","e-commerce","stock management"],"completion_date":null},{"name":"Analytical & Algorithm Skills","description":"Enhanced analytical skills through modules including Algorithms and Data Structures, and OO Analysis and Design. Frequently applied practical examples to analyse data and address technical issues.","type":"skill","status":"completed","tags":["algorithms","data structures","OO analysis","OO design","analytical thinking"],"completion_date":null},{"name":"Software Design Skills","description":"Designed and iteratively adapted both an online website and a software programme in third year, incorporating feedback from colleagues and peers.","type":"skill","status":"completed","tags":["software design","web design","iterative design","feedback-driven development"],"completion_date":null},{"name":"Modules: Software Testing, Security Penetration Testing, Real Time Systems, Software Project Management, Database Systems, Advanced Object Programming","description":"Completed a range of advanced modules covering software testing, security, real-time systems, project management, databases, and advanced OOP.","type":"skill","status":"completed","tags":["software testing","penetration testing","security","real-time systems","project management","database systems","OOP"],"completion_date":null}]},{"title":"Leaving Certificate","organization":"School, Town, Co. Cork","type":"education","start_date":"2009-09","end_date":"2010-06","achievements":[{"name":"Leaving Certificate – 400 Points","description":"Achieved 400 CAO points in the Irish Leaving Certificate examination.","type":"milestone","status":"completed","tags":["academic performance","Leaving Certificate"],"completion_date":"2010-06-01"}]},{"title":"Assistant IT Technician","organization":"EMC, Ovens, Co. Cork","type":"job","start_date":"2009-06","end_date":"2009-09","achievements":[{"name":"Organisation-Wide Network Mapping","description":"Assisted IT Technicians with network mapping throughout the organisation to ensure coverage was available to all areas.","type":"project","status":"completed","tags":["networking","network mapping","IT support"],"completion_date":null},{"name":"Cross-Functional Software Installation Project","description":"Involved in installing enterprise software as part of a multi-disciplinary project group involving Finance, IT, and HR departments.","type":"project","status":"completed","tags":["software installation","cross-functional teamwork","IT project"],"completion_date":null},{"name":"IT Support & Computer Maintenance","description":"Used initiative to provide support on basic IT-related duties and computer maintenance, learning by observing senior technicians.","type":"skill","status":"completed","tags":["IT support","computer maintenance","initiative"],"completion_date":null}]},{"title":"Senior Sales Assistant","organization":"The Store, Place, Co. Cork","type":"job","start_date":"2008-01","end_date":null,"achievements":[{"name":"Promoted to Senior Sales Assistant","description":"Assigned additional responsibilities as a Senior Sales Assistant in 2010 in recognition of consistent teamwork, customer service, and product knowledge.","type":"milestone","status":"completed","tags":["promotion","customer service","teamwork"],"completion_date":"2010-01-01"},{"name":"Team Supervision & Shift Management","description":"Supervises up to six staff members on the weekend shift, managing rotas, delegating tasks, and monitoring sales targets.","type":"skill","status":"in_progress","tags":["team leadership","supervision","rota management","delegation","sales targets"],"completion_date":null},{"name":"Staff Training & Upselling Programme","description":"Provides training to weekend staff to encourage upselling and highlight product promotions, helping the team exceed daily and monthly sales targets.","type":"skill","status":"in_progress","tags":["training","upselling","sales","coaching","target achievement"],"completion_date":null}]},{"title":"Volunteer – Meals On Wheels","organization":"Simon Community","type":"volunteer","start_date":"2010-01","end_date":null,"achievements":[{"name":"Weekly Meals On Wheels Delivery Volunteer","description":"Volunteers with the Simon Community on a weekly basis to deliver food through the Meals On Wheels programme.","type":"milestone","status":"in_progress","tags":["volunteering","community service","Simon Community"],"completion_date":null}]}],"unassigned_achievements":[{"name":"Soccer – League Final Winner & Team Captain","description":"Plays on the senior team for Town Soccer Club. Captained the team to win the league final in 2013.","type":"milestone","status":"completed","tags":["leadership","sports","soccer","captaincy"],"completion_date":"2013-01-01"},{"name":"Student Member of IT@Cork","description":"Active student member of IT@Cork, attending regular meetings and industry information sessions to stay current with the technology sector.","type":"event","status":"in_progress","tags":["networking","IT industry","professional development","IT@Cork"],"completion_date":null}]}'
            ),
        )

        # return Response(CVParseResultSerializer(result).data)


class CVImportView(APIView):
    permission_classes = [IsAuthenticated, CanParseCV, AchievementQuotaPermission]

    def post(self, request):
        serializer = CVParseResultSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CVParseResultDTO.from_dict(serializer.validated_data)
        imported = CVImportService.import_cv(user=request.user, result=result)

        return Response(
            CVImportResultSerializer({"imported": imported}).data,
            status=status.HTTP_201_CREATED,
        )
