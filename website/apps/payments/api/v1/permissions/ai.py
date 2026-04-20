from .base import Feature, FeaturePermission


class CanUseAI(FeaturePermission):
    features = [Feature.USE_AI_FULL]
