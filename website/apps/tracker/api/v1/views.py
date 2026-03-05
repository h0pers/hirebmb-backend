from rest_framework import status
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from apps.tracker.api.v1.filters import AchievementFilterSet, CareerEventFilterSet
from apps.tracker.api.v1.pagination import AchievementPagination
from apps.tracker.api.v1.serializers import (
    AchievementDocumentSerializer,
    AchievementLinkSerializer,
    AchievementSerializer,
    AdminAchievementSerializer,
    AdminCareerEventSerializer,
    CareerEventSerializer,
    CreateAchievementDocumentSerializer,
    OverviewAnalyticsSerializer,
    PeriodComparisonSerializer,
    PortfolioOverviewAnalyticsSerializer,
    SkillTagAnalyticsSerializer,
    TimelineAnalyticsSerializer,
    UpdateAchievementDocumentSerializer,
    UploadAchievementDocumentSerializer,
)
from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    CareerEvent,
)
from apps.tracker.services import TrackerAnalyticService

# Create your views here.


class AchievementViewSet(ModelViewSet):
    filterset_class = AchievementFilterSet
    serializer_class = AchievementSerializer
    pagination_class = AchievementPagination

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            # All achievements available only for staff users
            return Achievement.objects.all()
        return self.request.user.tracker_achievements.all()

    def get_serializer_class(self):
        user = self.request.user
        if user.is_staff:
            return AdminAchievementSerializer
        return self.serializer_class


class AchievementLinkViewSet(ModelViewSet):
    serializer_class = AchievementLinkSerializer

    def get_queryset(self):
        user = self.request.user
        achievement_pk = self.kwargs["achievement_pk"]

        if user.is_staff:
            # All links available only for staff users
            return AchievementLink.objects.filter(achievement=achievement_pk)

        return AchievementLink.objects.filter(
            achievement__user=user,
            achievement=achievement_pk,
        )

    def perform_create(self, serializer):
        achievement = get_object_or_404(Achievement, pk=self.kwargs["achievement_pk"])
        serializer.save(achievement=achievement)


class AchievementDocumentViewSet(ModelViewSet):
    serializer_class = AchievementDocumentSerializer

    def get_queryset(self):
        user = self.request.user
        achievement_pk = self.kwargs["achievement_pk"]

        if user.is_staff:
            # All documents available only for staff users
            return AchievementDocument.objects.filter(achievement=achievement_pk)

        return AchievementDocument.objects.filter(
            achievement__user=user,
            achievement=achievement_pk,
        )

    def perform_create(self, serializer):
        achievement = get_object_or_404(Achievement, pk=self.kwargs["achievement_pk"])
        serializer.save(achievement=achievement)

    def get_serializer_class(self):
        if self.action == "create":
            return CreateAchievementDocumentSerializer

        elif self.action in ("update", "partial_update"):
            return UpdateAchievementDocumentSerializer

        return self.serializer_class

    @action(
        detail=True,
        methods=["put"],
        serializer_class=UploadAchievementDocumentSerializer,
        parser_classes=[
            MultiPartParser,
        ],
    )
    def upload(self, request, *args, **kwargs):
        obj = self.get_object()
        serializer = self.get_serializer(instance=obj, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_200_OK)


class CareerEventViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CareerEventSerializer
    filterset_class = CareerEventFilterSet

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return CareerEvent.objects.all()
        return user.career_events.all()

    def get_serializer_class(self):
        if self.request.user.is_staff:
            return AdminCareerEventSerializer
        return self.serializer_class


class AnalyticsOverviewView(APIView):
    def get(self, request, *args, **kwargs):
        user = request.user
        overview_data = TrackerAnalyticService.get_overview_analytics(user=user)
        serializer = OverviewAnalyticsSerializer(overview_data)
        return Response(serializer.data)


class AnalyticsSkillsView(APIView):
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_skill_tags_analytics(user=user)
        serializer = SkillTagAnalyticsSerializer(data, many=True)
        return Response(serializer.data)


class AnalyticsTimelineView(APIView):
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_timeline_analytics(
            user=user,
            params=request.query_params,
        )
        serializer = TimelineAnalyticsSerializer(data)
        return Response(serializer.data)


class AnalyticsPortfolioView(APIView):
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_portfolio_overview_analytics(
            user=user,
        )
        serializer = PortfolioOverviewAnalyticsSerializer(data)
        return Response(serializer.data)


class AnalyticsPeriodComparisonView(APIView):
    def get(self, request, *args, **kwargs):
        user = request.user
        data = TrackerAnalyticService.get_period_comparison_analytics(
            user=user,
            params=request.query_params,
        )
        serializer = PeriodComparisonSerializer(data)
        return Response(serializer.data)
