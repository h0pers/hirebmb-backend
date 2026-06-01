from django.apps import AppConfig


class CustomUserConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.authentication"

    def ready(self):
        import auth_kit.serializers  # noqa: F401

        import apps.authentication.signals  # noqa: F401
        from apps.authentication.admin import register_third_party_admins

        register_third_party_admins()
