from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from stripe import StripeError

from apps.payments.exceptions import StripeAPIException
from apps.payments.models import Product
from apps.payments.services import (
    CheckoutData,
    CreateCustomerPortalDTO,
    StripeCheckoutService,
    StripeCustomerPortalService,
    StripeCustomerService,
    StripeSubscriptionService,
)

from .schema import (
    cancel_subscription_schema,
    checkout_schema,
    current_subscription_schema,
    customer_portal_schema,
    product_list_schema,
    renew_subscription_schema,
    switch_subscription_preview_schema,
    switch_subscription_schema,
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


class StripeAPIView(GenericAPIView):
    """Base view for endpoints that talk to Stripe."""

    def handle_exception(self, exc):
        if isinstance(exc, StripeError):
            exc = StripeAPIException()
        return super().handle_exception(exc)


@product_list_schema
class ProductListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProductSerializer
    queryset = Product.active_objects.prefetch_related(
        "prices", "productfeature_set__feature"
    )


@checkout_schema
class CheckoutView(StripeAPIView):
    serializer_class = CheckoutSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        checkout_session = StripeCheckoutService.create_subscription_checkout(
            data=CheckoutData(
                user=request.user,
                price=serializer.validated_data["price_id"],
                stripe_customer=serializer.validated_data["stripe_customer"],
                cancel_url=request.build_absolute_uri(reverse("tracker:billing")),
                success_url=request.build_absolute_uri(reverse("tracker:billing")),
            )
        )
        out_serializer = CheckoutOutSerializer({"checkout_url": checkout_session.url})
        return Response(out_serializer.data)


@customer_portal_schema
class CustomerPortalView(StripeAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        dto = CreateCustomerPortalDTO(
            user=request.user,
            return_url=request.build_absolute_uri(reverse("tracker:billing")),
        )
        portal_session = StripeCustomerPortalService.create_customer_portal_session(dto)
        out_serializer = CustomerPortalOutSerializer({"portal_url": portal_session.url})
        return Response(out_serializer.data)


@cancel_subscription_schema
class CancelSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CancelSubscriptionSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        StripeSubscriptionService.cancel_subscription(
            serializer.validated_data["current_subscription"]
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@switch_subscription_schema
class SwitchSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSwitchSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subscription = serializer.validated_data["current_subscription"]
        client_secret = StripeSubscriptionService.switch_subscription(
            subscription,
            serializer.validated_data["price_id"],
        )
        ctx = self.get_serializer_context()
        ctx["client_secret"] = client_secret
        return Response(SubscriptionSwitchOutSerializer(subscription, context=ctx).data)


@switch_subscription_preview_schema
class SwitchSubscriptionPreviewView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PreviewSubscriptionSwitchSerializer

    def get(self, request):
        serializer = self.get_serializer(data=request.GET)
        serializer.is_valid(raise_exception=True)

        invoice = StripeSubscriptionService.preview_subscription_switch(
            serializer.validated_data["current_subscription"],
            serializer.validated_data["price_id"],
        )
        out_serializer = PreviewSubscriptionSwitchOutSerializer(invoice)
        return Response(out_serializer.data)


@current_subscription_schema
class CurrentSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSerializer

    def get(self, request):
        current_subscription = StripeCustomerService.get_active_subscription(
            request.user
        )
        if current_subscription is None:
            raise NotFound("No active subscription")
        return Response(self.get_serializer(current_subscription).data)


@renew_subscription_schema
class RenewSubscriptionView(StripeAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RenewSubscriptionSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        StripeSubscriptionService.renew_subscription(
            serializer.validated_data["current_subscription"]
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
