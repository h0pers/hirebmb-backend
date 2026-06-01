from apps.payments.api.permissions import Feature, FeaturePermission


class CanChatWithAI(FeaturePermission):
    features = [Feature.CHAT_WITH_AI]
