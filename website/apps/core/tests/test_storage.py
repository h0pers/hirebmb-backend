from unittest.mock import patch

from django.test import override_settings

from apps.core.storage import MediaStorage, StaticStorage


class TestStaticStorage:
    def test_location(self):
        assert StaticStorage.location == "static"

    def test_file_overwrite(self):
        assert StaticStorage.file_overwrite is True

    def test_default_acl(self):
        assert StaticStorage.default_acl == "public-read"


class TestMediaStorage:
    def test_location(self):
        assert MediaStorage.location == "media"

    def test_file_overwrite_disabled(self):
        assert MediaStorage.file_overwrite is False

    def test_default_acl_private(self):
        assert MediaStorage.default_acl == "private"

    def test_custom_domain_disabled(self):
        assert MediaStorage.custom_domain is False

    @override_settings(
        AWS_S3_ENDPOINT_URL="http://minio:9000/",
        AWS_STORAGE_BUCKET_NAME="bucket",
        AWS_S3_CUSTOM_DOMAIN="cdn.example.com",
    )
    def test_url_replaces_internal_with_custom_domain(self):
        storage = MediaStorage()
        signed = "http://minio:9000/bucket/media/file.png?X-Amz-Signature=abc"
        with patch("apps.core.storage.S3Boto3Storage.url", return_value=signed):
            url = storage.url("media/file.png")
        assert url == "https://cdn.example.com/media/file.png?X-Amz-Signature=abc"

    @override_settings(
        AWS_S3_ENDPOINT_URL="http://minio:9000/",
        AWS_STORAGE_BUCKET_NAME="bucket",
        AWS_S3_CUSTOM_DOMAIN="cdn.example.com",
    )
    def test_url_forwards_arguments(self):
        storage = MediaStorage()
        with patch(
            "apps.core.storage.S3Boto3Storage.url",
            return_value="http://minio:9000/bucket/x",
        ) as super_url:
            storage.url(
                "media/file.png", parameters={"a": 1}, expire=60, http_method="GET"
            )
        super_url.assert_called_once_with("media/file.png", {"a": 1}, 60, "GET")
