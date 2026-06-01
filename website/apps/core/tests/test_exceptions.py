import pytest

from apps.core.exceptions import AppError


def test_app_error_is_exception():
    assert issubclass(AppError, Exception)


def test_app_error_raisable():
    with pytest.raises(AppError):
        raise AppError("boom")


def test_app_error_message():
    exc = AppError("something failed")
    assert str(exc) == "something failed"
