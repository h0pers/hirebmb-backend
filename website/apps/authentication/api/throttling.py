from allauth.core import ratelimit
from rest_framework.throttling import BaseThrottle


class AllauthActionThrottle(BaseThrottle):
    """DRF throttle backed by allauth's ACCOUNT_RATE_LIMITS cache-based limiter."""

    action: str

    def allow_request(self, request, view):
        user = request.user if request.user.is_authenticated else None
        return bool(ratelimit.consume(request, action=self.action, user=user))


class ManageEmailThrottle(AllauthActionThrottle):
    action = "manage_email"
