from django.db import models


class MarketingFeature(models.Model):
    """Reusable marketing bullet shown on pricing cards. Not tied to permissions."""

    text = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.text
