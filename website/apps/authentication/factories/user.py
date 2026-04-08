import factory
from django.conf import settings
from factory.django import DjangoModelFactory


class UserFactory(DjangoModelFactory):
    class Meta:
        model = settings.AUTH_USER_MODEL
        django_get_or_create = ("email",)

    email = factory.Sequence(lambda n: f"{n}mail@example.com")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    is_active = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        manager = cls._get_manager(model_class)
        password = kwargs.pop("password", None)

        # Use get_or_create keyed on email so re-running doesn't fail on the unique constraint
        get_or_create_fields = cls._meta.django_get_or_create
        if get_or_create_fields:
            lookup = {k: kwargs.pop(k) for k in get_or_create_fields if k in kwargs}
            try:
                user = manager.get(**lookup)
            except model_class.DoesNotExist:
                user = manager.create_user(**lookup, **kwargs)
        else:
            user = manager.create_user(*args, **kwargs)

        if password:
            user.set_password(password)
            user.save(update_fields=["password"])
        return user
