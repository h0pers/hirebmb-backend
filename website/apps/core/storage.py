from urllib.parse import urljoin

from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage, S3StaticStorage


class StaticStorage(S3StaticStorage):
    location = "static"
    file_overwrite = True
    default_acl = "public-read"


class MediaStorage(S3Boto3Storage):
    location = "media"
    file_overwrite = False
    default_acl = "private"
    custom_domain = False

    def url(self, name, parameters=None, expire=None, http_method=None):
        """Replace internal domain with custom domain for signed URLs."""
        url = super().url(name, parameters, expire, http_method)
        custom_url = url.replace(
            urljoin(settings.AWS_S3_ENDPOINT_URL, settings.AWS_STORAGE_BUCKET_NAME),
            f"{self.url_protocol}//{settings.AWS_S3_CUSTOM_DOMAIN}",
        )
        return custom_url
