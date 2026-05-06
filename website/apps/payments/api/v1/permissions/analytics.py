from .base import Feature, FeaturePermission


class CanViewAnalyticsOverview(FeaturePermission):
    features = [Feature.VIEW_ANALYTICS_FULL, Feature.VIEW_ANALYTICS_OVERVIEW]


class CanViewAnalyticsTimeline(FeaturePermission):
    features = [Feature.VIEW_ANALYTICS_FULL, Feature.VIEW_ANALYTICS_TIMELINE]


class CanViewAnalyticsSkills(FeaturePermission):
    features = [Feature.VIEW_ANALYTICS_FULL, Feature.VIEW_ANALYTICS_SKILLS]


class CanViewAnalyticsPortfolio(FeaturePermission):
    features = [Feature.VIEW_ANALYTICS_FULL, Feature.VIEW_ANALYTICS_PORTFOLIO]


class CanViewAnalyticsComparison(FeaturePermission):
    features = [Feature.VIEW_ANALYTICS_FULL, Feature.VIEW_ANALYTICS_COMPARISON]
