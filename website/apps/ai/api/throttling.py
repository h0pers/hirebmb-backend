from rest_framework.throttling import UserRateThrottle


class AiMessageThrottle(UserRateThrottle):
    scope = "ai_message"
