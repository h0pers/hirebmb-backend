import stripe
from django.conf import settings
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from stripe import StripeError

from apps.payments.exceptions import StripeAPIException
from apps.payments.models import Product
from apps.payments.services import (
    CheckoutData,
    StripeCheckoutService,
    StripeCustomerPortalService,
    StripeCustomerService,
    StripeSubscriptionService,
)

from .serializers.checkout import CheckoutOutSerializer, CheckoutSerializer
from .serializers.customer_portal import CustomerPortalOutSerializer
from .serializers.products import ProductSerializer
from .serializers.subscriptions import (
    CancelSubscriptionSerializer,
    PreviewSubscriptionSwitchOutSerializer,
    PreviewSubscriptionSwitchSerializer,
    RenewSubscriptionSerializer,
    SubscriptionSerializer,
    SubscriptionSwitchOutSerializer,
    SubscriptionSwitchSerializer,
)

stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeAPIView(GenericAPIView):
    """
    Base view for endpoints that talk to Stripe.
    """

    def handle_exception(self, exc):
        if isinstance(exc, StripeError):
            try:
                self._handle_stripe_error(exc)
            except StripeAPIException as api_exc:
                exc = api_exc
        return super().handle_exception(exc)

    @staticmethod
    def _handle_stripe_error(exc: StripeError):
        raise StripeAPIException()


class ProductListView(ListAPIView):
    """
    Returns active products and their prices.
    """

    permission_classes = [AllowAny]
    serializer_class = ProductSerializer
    queryset = Product.objects.filter(is_active=True).prefetch_related("prices")


class CheckoutView(StripeAPIView):
    """
    Creates a Stripe Checkout Session for a subscription
    """

    serializer_class = CheckoutSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        price_id = serializer.validated_data["price_id"]

        checkout_data = CheckoutData(
            user=user,
            price_id=price_id,
        )
        checkout_session = StripeCheckoutService.create_subscription_checkout(
            data=checkout_data
        )

        out_data = {
            "session_id": checkout_session.id,
        }
        out_serializer = CheckoutOutSerializer(out_data)

        return Response(out_serializer.data)


class CustomerPortalView(StripeAPIView):
    """
    Creates a Stripe Billing Portal session for the current user.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user
        portal_session = StripeCustomerPortalService.create_customer_portal_session(
            user
        )
        out_data = {
            "portal_url": portal_session.url,
        }
        out_serializer = CustomerPortalOutSerializer(out_data)
        return Response(out_serializer.data)


class CancelSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CancelSubscriptionSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        current_subscription = serializer.validated_data["current_subscription"]
        StripeSubscriptionService.cancel_subscription(current_subscription)
        return Response()


class SwitchSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSwitchSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        current_subscription = serializer.validated_data["current_subscription"]
        new_price = serializer.validated_data["price_id"]
        stripe_subscription = StripeSubscriptionService.switch_subscription(
            current_subscription,
            new_price,
        )
        out_serializer = SubscriptionSwitchOutSerializer(stripe_subscription)
        return Response(out_serializer.data)


class SwitchSubscriptionPreviewView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PreviewSubscriptionSwitchSerializer

    @method_decorator(
        extend_schema(
            parameters=[
                OpenApiParameter(
                    name="price_id",
                    location=OpenApiParameter.QUERY,
                    type=OpenApiTypes.STR,
                    required=True,
                ),
            ]
        )
    )
    def get(self, request):
        serializer = self.get_serializer(data=request.GET)
        serializer.is_valid(raise_exception=True)

        current_subscription = serializer.validated_data["current_subscription"]
        new_price = serializer.validated_data["price_id"]

        invoice = StripeSubscriptionService.preview_subscription_switch(
            current_subscription,
            new_price,
        )
        invoice["proration_lines"] = invoice["lines"]["data"]
        out_serializer = PreviewSubscriptionSwitchOutSerializer(invoice)
        return Response(out_serializer.data)


class CurrentSubscriptionView(StripeAPIView):
    """
    Returns the current subscription for the authenticated user.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSerializer

    def get(self, request):
        user = self.request.user
        current_subscription = StripeCustomerService.get_active_subscription(user)

        if current_subscription is None:
            raise NotFound(_("No active subscription"))

        serializer = self.get_serializer(current_subscription)
        return Response(serializer.data)


class RenewSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RenewSubscriptionSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        current_subscription = serializer.validated_data["current_subscription"]
        StripeSubscriptionService.renew_subscription(current_subscription)
        return Response()
