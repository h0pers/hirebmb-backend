from django.core.files import File
from django.core.validators import BaseValidator
from django.utils.translation import gettext_lazy as _


class MaxFileSizeValidator(BaseValidator):
    message = _("File size must not exceed %(limit_value)s bytes.")
    code = "max_file_size"

    def compare(self, a: int, b: int) -> bool:
        return a > b

    def clean(self, value: File) -> int:
        return value.size
