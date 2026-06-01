import pytest

from apps.core.tracking.exceptions import TrackingError


def test_tracking_error_is_exception():
    assert issubclass(TrackingError, Exception)


def test_tracking_error_raisable():
    with pytest.raises(TrackingError):
        raise TrackingError("provider down")


def test_tracking_error_message():
    exc = TrackingError("bad response")
    assert str(exc) == "bad response"
