import factory
from factory.django import DjangoModelFactory

from apps.authentication.factories.user import UserFactory
from apps.payments.models import StripeCustomer


class StripeCustomerFactory(DjangoModelFactory):
    class Meta:
        model = StripeCustomer
        django_get_or_create = ("stripe_customer_id",)

    user = factory.SubFactory(UserFactory)
    stripe_customer_id = factory.Sequence(lambda n: f"cus_{n}")
    has_used_trial = False
