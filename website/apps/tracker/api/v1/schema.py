from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status

from apps.tracker.models import Achievement, CareerEvent

from .serializers import (
    AchievementBatchResultSerializer,
    AchievementBatchSerializer,
    AchievementDocumentSerializer,
    AchievementLinkSerializer,
    AchievementReorderSerializer,
    AchievementSerializer,
    AchievementStatsSerializer,
    AchievementTagSerializer,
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

_TAGS_TRACKER = ["Tracker"]
_TAGS_ANALYTICS = ["Analytics"]

_not_found = OpenApiResponse(description="Not found")

# --- Achievements ---

achievement_schema = extend_schema_view(
    list=extend_schema(
        summary="List achievements",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: AchievementSerializer(many=True)},
        parameters=[
            OpenApiParameter(
                name="search",
                type=OpenApiTypes.STR,
                description="Full-text search across achievement fields.",
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                many=True,
                enum=[s[0] for s in Achievement.Status.choices],
                description="Filter by status. Can be repeated.",
            ),
            OpenApiParameter(
                name="type",
                type=OpenApiTypes.STR,
                many=True,
                enum=[t[0] for t in Achievement.Type.choices],
                description="Filter by type. Can be repeated.",
            ),
            OpenApiParameter(
                name="tags_any",
                type=OpenApiTypes.STR,
                many=True,
                description="Filter by tag slugs (match any).",
            ),
            OpenApiParameter(
                name="tags_all",
                type=OpenApiTypes.STR,
                many=True,
                description="Filter by tag slugs (match all).",
            ),
            OpenApiParameter(
                name="completion_date_after",
                type=OpenApiTypes.DATETIME,
                description="Completion date range start.",
            ),
            OpenApiParameter(
                name="completion_date_before",
                type=OpenApiTypes.DATETIME,
                description="Completion date range end.",
            ),
            OpenApiParameter(
                name="career_event",
                type=OpenApiTypes.INT,
                description="Filter by career event ID.",
            ),
            OpenApiParameter(
                name="career_event__isnull",
                type=OpenApiTypes.BOOL,
                description="Pass true to return only unassigned achievements (no career event).",
            ),
        ],
    ),
    create=extend_schema(
        summary="Create achievement",
        tags=_TAGS_TRACKER,
        request=AchievementSerializer,
        responses={status.HTTP_201_CREATED: AchievementSerializer},
    ),
    retrieve=extend_schema(
        summary="Get achievement",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_200_OK: AchievementSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    update=extend_schema(
        summary="Update achievement",
        tags=_TAGS_TRACKER,
        request=AchievementSerializer,
        responses={
            status.HTTP_200_OK: AchievementSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    partial_update=extend_schema(
        summary="Partially update achievement",
        tags=_TAGS_TRACKER,
        request=AchievementSerializer,
        responses={
            status.HTTP_200_OK: AchievementSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    destroy=extend_schema(
        summary="Delete achievement",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Deleted"),
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    tags=extend_schema(
        summary="List achievement tags",
        description="Returns all tags used on the authenticated user's achievements. Not paginated.",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: AchievementTagSerializer(many=True)},
    ),
    reorder=extend_schema(
        summary="Reorder achievements",
        description=(
            "Accepts an ordered list of achievement IDs and persists their display order. "
            "All IDs must belong to the authenticated user."
        ),
        tags=_TAGS_TRACKER,
        request=AchievementReorderSerializer,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Order saved"),
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="One or more achievements not found or not owned by user"
            ),
        },
    ),
    stats=extend_schema(
        summary="Achievement stats",
        description="Returns total and per-status counts for the authenticated user's achievements. Accepts the same filter params as the list endpoint.",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: AchievementStatsSerializer},
    ),
    batch=extend_schema(
        summary="Batch update and delete achievements",
        description=(
            "Atomically updates and deletes achievements in a single request. "
            "All IDs must belong to the authenticated user — any unknown or foreign ID raises 404."
        ),
        tags=_TAGS_TRACKER,
        request=AchievementBatchSerializer,
        responses={
            status.HTTP_200_OK: AchievementBatchResultSerializer,
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="One or more achievement IDs not found or not owned by user"
            ),
        },
    ),
)

# --- Achievement Links ---

achievement_link_schema = extend_schema_view(
    list=extend_schema(
        summary="List achievement links",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: AchievementLinkSerializer(many=True)},
    ),
    create=extend_schema(
        summary="Add link to achievement",
        tags=_TAGS_TRACKER,
        request=AchievementLinkSerializer,
        responses={status.HTTP_201_CREATED: AchievementLinkSerializer},
    ),
    retrieve=extend_schema(
        summary="Get achievement link",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_200_OK: AchievementLinkSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    update=extend_schema(
        summary="Update achievement link",
        tags=_TAGS_TRACKER,
        request=AchievementLinkSerializer,
        responses={
            status.HTTP_200_OK: AchievementLinkSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    partial_update=extend_schema(
        summary="Partially update achievement link",
        tags=_TAGS_TRACKER,
        request=AchievementLinkSerializer,
        responses={
            status.HTTP_200_OK: AchievementLinkSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    destroy=extend_schema(
        summary="Delete achievement link",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Deleted"),
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
)

# --- Achievement Documents ---

achievement_document_schema = extend_schema_view(
    list=extend_schema(
        summary="List achievement documents",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: AchievementDocumentSerializer(many=True)},
    ),
    create=extend_schema(
        summary="Upload document to achievement",
        tags=_TAGS_TRACKER,
        request={"multipart/form-data": AchievementDocumentSerializer},
        responses={status.HTTP_201_CREATED: AchievementDocumentSerializer},
    ),
    retrieve=extend_schema(
        summary="Get achievement document",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_200_OK: AchievementDocumentSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    update=extend_schema(
        summary="Update achievement document",
        tags=_TAGS_TRACKER,
        request={"multipart/form-data": UpdateAchievementDocumentSerializer},
        responses={
            status.HTTP_200_OK: AchievementDocumentSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    partial_update=extend_schema(
        summary="Partially update achievement document",
        tags=_TAGS_TRACKER,
        request={"multipart/form-data": UpdateAchievementDocumentSerializer},
        responses={
            status.HTTP_200_OK: AchievementDocumentSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    destroy=extend_schema(
        summary="Delete achievement document",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Deleted"),
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
)

# --- Career Events ---

career_event_schema = extend_schema_view(
    list=extend_schema(
        summary="List career events",
        tags=_TAGS_TRACKER,
        responses={status.HTTP_200_OK: CareerEventSerializer(many=True)},
        parameters=[
            OpenApiParameter(
                name="type",
                type=OpenApiTypes.STR,
                many=True,
                enum=[t[0] for t in CareerEvent.Type.choices],
                description="Filter by event type. Can be repeated.",
            ),
            OpenApiParameter(
                name="is_current",
                type=OpenApiTypes.BOOL,
                description="True returns ongoing events (no end date), False returns past events.",
            ),
        ],
    ),
    create=extend_schema(
        summary="Create career event",
        tags=_TAGS_TRACKER,
        request=CareerEventSerializer,
        responses={status.HTTP_201_CREATED: CareerEventSerializer},
    ),
    retrieve=extend_schema(
        summary="Get career event",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_200_OK: CareerEventSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    update=extend_schema(
        summary="Update career event",
        tags=_TAGS_TRACKER,
        request=CareerEventSerializer,
        responses={
            status.HTTP_200_OK: CareerEventSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    partial_update=extend_schema(
        summary="Partially update career event",
        tags=_TAGS_TRACKER,
        request=CareerEventSerializer,
        responses={
            status.HTTP_200_OK: CareerEventSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    destroy=extend_schema(
        summary="Delete career event",
        tags=_TAGS_TRACKER,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Deleted"),
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
)

# --- Analytics ---

analytics_overview_schema = extend_schema(
    summary="Overview analytics",
    description="Returns aggregated achievement counts and completion stats for the user.",
    tags=_TAGS_ANALYTICS,
    responses={status.HTTP_200_OK: OverviewAnalyticsSerializer},
)

analytics_skills_schema = extend_schema(
    summary="Skills analytics",
    description="Returns achievement counts grouped by skill tag.",
    tags=_TAGS_ANALYTICS,
    responses={status.HTTP_200_OK: SkillTagAnalyticsSerializer(many=True)},
)

analytics_timeline_schema = extend_schema(
    summary="Timeline analytics",
    description="Returns achievement counts over time, grouped by a configurable period.",
    tags=_TAGS_ANALYTICS,
    responses={status.HTTP_200_OK: TimelineAnalyticsSerializer},
)

analytics_portfolio_schema = extend_schema(
    summary="Portfolio analytics",
    description="Returns a portfolio overview including type distribution, proof stats, and funnel.",
    tags=_TAGS_ANALYTICS,
    responses={status.HTTP_200_OK: PortfolioOverviewAnalyticsSerializer},
)

analytics_period_comparison_schema = extend_schema(
    summary="Period comparison analytics",
    description="Compares achievement stats between two time periods.",
    tags=_TAGS_ANALYTICS,
    responses={status.HTTP_200_OK: PeriodComparisonSerializer},
)

# --- Reports ---

_TAGS_REPORTS = ["Reports"]

report_schema = extend_schema_view(
    list=extend_schema(
        summary="List reports",
        tags=_TAGS_REPORTS,
        responses={status.HTTP_200_OK: ReportSerializer(many=True)},
    ),
    create=extend_schema(
        summary="Create report",
        description=(
            "Creates a report and immediately enqueues snapshot generation. "
            "The report will have status 'generating' until the background task completes."
        ),
        tags=_TAGS_REPORTS,
        request=ReportCreateSerializer,
        responses={status.HTTP_201_CREATED: ReportSerializer},
    ),
    retrieve=extend_schema(
        summary="Get report",
        tags=_TAGS_REPORTS,
        responses={
            status.HTTP_200_OK: ReportSerializer,
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
    destroy=extend_schema(
        summary="Delete report",
        tags=_TAGS_REPORTS,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Deleted"),
            status.HTTP_404_NOT_FOUND: _not_found,
        },
    ),
)
