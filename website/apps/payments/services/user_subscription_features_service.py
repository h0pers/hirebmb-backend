from django.contrib.auth.models import AbstractUser

from apps.payments.api.permissions import Feature


class UserSubscriptionFeaturesService:
    @staticmethod
    def get_features(user: AbstractUser) -> dict[str, bool]:
        return {
            feature.name.lower(): user.has_perm(feature.value) for feature in Feature
        }
