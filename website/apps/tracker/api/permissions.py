from apps.payments.api.permissions import Feature, FeaturePermission


class CanCreateAchievement(FeaturePermission):
    features = [Feature.CREATE_ACHIEVEMENT]


class CanUploadDocuments(FeaturePermission):
    features = [Feature.UPLOAD_DOCUMENTS]


class CanImportCV(FeaturePermission):
    features = [Feature.IMPORT_CV]


class CanCreateCareerEvent(FeaturePermission):
    features = [Feature.CREATE_CAREER_EVENT]


class CanGenerateReport(FeaturePermission):
    features = [Feature.GENERATE_REPORT]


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
