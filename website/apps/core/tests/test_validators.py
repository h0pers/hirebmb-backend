from datetime import timedelta
from unittest.mock import Mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.core.validators import MaxFileSizeValidator, validate_future_datetime


class TestMaxFileSizeValidator:
    def test_passes_when_below_limit(self):
        validator = MaxFileSizeValidator(limit_value=100)
        file = Mock(size=50)
        validator(file)

    def test_passes_when_equal_to_limit(self):
        validator = MaxFileSizeValidator(limit_value=100)
        file = Mock(size=100)
        validator(file)

    def test_rejects_when_above_limit(self):
        validator = MaxFileSizeValidator(limit_value=100)
        file = Mock(size=101)
        with pytest.raises(ValidationError) as info:
            validator(file)
        assert info.value.code == "max_file_size"

    def test_compare_returns_true_for_oversize(self):
        validator = MaxFileSizeValidator(limit_value=100)
        assert validator.compare(101, 100) is True
        assert validator.compare(100, 100) is False
        assert validator.compare(99, 100) is False

    def test_clean_returns_file_size(self):
        validator = MaxFileSizeValidator(limit_value=100)
        file = Mock(size=42)
        assert validator.clean(file) == 42


class TestValidateFutureDatetime:
    def test_accepts_future(self):
        validate_future_datetime(timezone.now() + timedelta(hours=1))

    def test_rejects_now(self):
        with pytest.raises(ValidationError) as info:
            validate_future_datetime(timezone.now())
        assert info.value.code == "not_future"

    def test_rejects_past(self):
        with pytest.raises(ValidationError) as info:
            validate_future_datetime(timezone.now() - timedelta(seconds=1))
        assert info.value.code == "not_future"
