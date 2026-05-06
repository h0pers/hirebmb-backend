from rest_framework.throttling import UserRateThrottle


class CVParseThrottle(UserRateThrottle):
    scope = "cv_parse"
