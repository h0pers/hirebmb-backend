from types import SimpleNamespace

import pytest
from django.test import Client
from django.urls import reverse
from stripe import SignatureVerificationError

from apps.payments.factories import StripeWebhookEventFactory
from apps.payments.models import StripeWebhookEvent

pytestmark = pytest.mark.django_db


@pytest.fixture
def url():
    return reverse("payments:webhook")


@pytest.fixture
def client():
    return Client()


def _event(event_id="evt_1", event_type="customer.subscription.updated"):
    return SimpleNamespace(
        id=event_id,
        type=event_type,
        created=1_700_000_000,
        data=SimpleNamespace(object=SimpleNamespace(id="sub_1")),
    )


class TestWebhookView:
    def test_invalid_signature_returns_400(self, client, url, mocker):
        mocker.patch(
            "stripe.Webhook.construct_event",
            side_effect=SignatureVerificationError("bad sig", "sig"),
        )
        response = client.post(url, data=b"{}", content_type="application/json")
        assert response.status_code == 400

    def test_invalid_payload_returns_400(self, client, url, mocker):
        mocker.patch(
            "stripe.Webhook.construct_event", side_effect=ValueError("bad json")
        )
        response = client.post(url, data=b"x", content_type="application/json")
        assert response.status_code == 400

    def test_duplicate_event_returns_200_skipped(self, client, url, mocker):
        StripeWebhookEventFactory(event_id="evt_dup")
        mocker.patch(
            "stripe.Webhook.construct_event",
            return_value=_event(event_id="evt_dup"),
        )
        handle = mocker.patch("apps.payments.views.StripeWebhookHandler.handle")
        response = client.post(url, data=b"{}", content_type="application/json")
        assert response.status_code == 200
        handle.assert_not_called()

    def test_success_records_and_marks_processed(self, client, url, mocker):
        mocker.patch(
            "stripe.Webhook.construct_event",
            return_value=_event(event_id="evt_new"),
        )
        mocker.patch("apps.payments.views.StripeWebhookHandler.handle")
        response = client.post(url, data=b"{}", content_type="application/json")
        assert response.status_code == 200
        row = StripeWebhookEvent.objects.get(event_id="evt_new")
        assert row.processed_at is not None

    def test_handler_invoked_with_event(self, client, url, mocker):
        event = _event(event_id="evt_call")
        mocker.patch("stripe.Webhook.construct_event", return_value=event)
        handler_cls = mocker.patch("apps.payments.views.StripeWebhookHandler")
        client.post(url, data=b"{}", content_type="application/json")
        handler_cls.assert_called_once_with(event)
        handler_cls.return_value.handle.assert_called_once()
