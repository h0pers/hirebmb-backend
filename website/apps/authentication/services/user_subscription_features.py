from dataclasses import dataclass

from apps.payments.api.v1.permissions import Feature


@dataclass
class UserSubscriptionFeaturesDTO:
    # Analytics
    view_analytics_overview: bool
    view_analytics_timeline: bool
    view_analytics_skills: bool
    view_analytics_portfolio: bool
    view_analytics_comparison: bool
    view_analytics_full: bool
    # Reports
    generate_report: bool
    # AI
    use_ai_full: bool
    # Documents
    upload_documents: bool
    # Achievements
    create_achievement_unlimited: bool
    parse_cv: bool

    def to_dict(self) -> dict:
        return self.__dict__


class UserSubscriptionFeaturesService:
    @staticmethod
    def get_features(user) -> UserSubscriptionFeaturesDTO:
        return UserSubscriptionFeaturesDTO(
            # Analytics
            view_analytics_overview=user.has_perm(Feature.VIEW_ANALYTICS_OVERVIEW),
            view_analytics_timeline=user.has_perm(Feature.VIEW_ANALYTICS_TIMELINE),
            view_analytics_skills=user.has_perm(Feature.VIEW_ANALYTICS_SKILLS),
            view_analytics_portfolio=user.has_perm(Feature.VIEW_ANALYTICS_PORTFOLIO),
            view_analytics_comparison=user.has_perm(Feature.VIEW_ANALYTICS_COMPARISON),
            view_analytics_full=user.has_perm(Feature.VIEW_ANALYTICS_FULL),
            # Reports
            generate_report=user.has_perm(Feature.GENERATE_REPORT),
            # AI
            use_ai_full=user.has_perm(Feature.USE_AI_FULL),
            # Documents
            upload_documents=user.has_perm(Feature.UPLOAD_DOCUMENTS),
            # Achievements
            create_achievement_unlimited=user.has_perm(
                Feature.CREATE_ACHIEVEMENT_UNLIMITED
            ),
            parse_cv=user.has_perm(Feature.PARSE_CV),
        )
