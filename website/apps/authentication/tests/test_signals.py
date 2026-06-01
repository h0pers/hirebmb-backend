import pytest
from allauth.account.signals import user_signed_up

from apps.authentication.factories.user import UserFactory

pytestmark = pytest.mark.django_db


class TestOnUserSignedUp:
    def test_tracks_registration_and_identifies(self, mocker):
        track = mocker.patch("apps.authentication.tracking.TrackingService.track")
        identify = mocker.patch("apps.authentication.tracking.TrackingService.identify")
        user = UserFactory(email="signup@example.com")

        user_signed_up.send(sender=user.__class__, request=None, user=user)

        track.assert_called_once()
        track_kwargs = track.call_args.kwargs
        assert track_kwargs["user_id"] == str(user.pk)
        assert track_kwargs["email"] == "signup@example.com"

        identify.assert_called()
        last = identify.call_args
        assert last.kwargs["user_id"] == str(user.pk)
        assert last.kwargs["email"] == "signup@example.com"
        traits = last.kwargs["traits"]
        assert traits["firstName"] == user.first_name
        assert traits["lastName"] == user.last_name
        assert "createdAt" in traits


class TestOnUserUpdated:
    def test_identify_not_called_on_create(self, mocker):
        identify = mocker.patch("apps.authentication.tracking.TrackingService.identify")
        UserFactory(email="brand-new@example.com")
        for call in identify.call_args_list:
            assert call.kwargs.get("email") != "brand-new@example.com"

    def test_identify_called_on_update(self, mocker):
        user = UserFactory()
        identify = mocker.patch("apps.authentication.tracking.TrackingService.identify")
        user.first_name = "Renamed"
        user.save()

        identify.assert_called()
        kwargs = identify.call_args.kwargs
        assert kwargs["user_id"] == str(user.pk)
        assert kwargs["email"] == user.email
        assert kwargs["traits"]["firstName"] == "Renamed"
        assert kwargs["traits"]["lastName"] == user.last_name
