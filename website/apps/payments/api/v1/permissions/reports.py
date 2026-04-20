from .base import Feature, FeaturePermission


class CanGenerateReport(FeaturePermission):
    features = [Feature.GENERATE_REPORT]
