from rest_framework.pagination import PageNumberPagination


class AchievementPagination(PageNumberPagination):
    page_size = 15
