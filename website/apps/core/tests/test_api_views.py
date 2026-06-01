import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


def test_health_returns_ok(client):
    url = reverse("api:core:health")
    resp = client.get(url)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json() == {"status": "ok"}


def test_health_path_is_under_api(client):
    resp = client.get("/api/health/")
    assert resp.status_code == status.HTTP_200_OK


def test_health_allows_unauthenticated(client):
    client.credentials()
    resp = client.get("/api/health/")
    assert resp.status_code == status.HTTP_200_OK


def test_health_rejects_post(client):
    resp = client.post("/api/health/")
    assert resp.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
