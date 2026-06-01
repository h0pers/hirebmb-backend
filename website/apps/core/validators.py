from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.validators import BaseValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class MaxFileSizeValidator(BaseValidator):
    message = _("File size must not exceed %(limit_value)s bytes.")
    code = "max_file_size"

    def compare(self, a: int, b: int) -> bool:
        return a > b

    def clean(self, value: File) -> int:
        return value.size


def validate_future_datetime(value: datetime) -> None:
    """Reject datetimes that are not strictly in the future."""
    if value <= timezone.now():
        raise ValidationError(
            _("Must be a date and time in the future."),
            code="not_future",
        )
