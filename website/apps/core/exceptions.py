from rest_framework.exceptions import APIException


class AppError(APIException):
    """Base exception for all application errors."""
