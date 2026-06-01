from django.conf import settings
from django.urls import reverse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.payments.services import (
    CheckoutData,
    CreateCustomerPortalDTO,
    PlanService,
    QuotaService,
    StripeCheckoutService,
    StripeCustomerPortalService,
    StripeCustomerService,
    StripeSubscriptionService,
)

from .filters import PlanFilter
from .schema import (
    cancel_subscription_schema,
    checkout_schema,
    current_subscription_schema,
    customer_portal_schema,
    renew_subscription_schema,
    switch_subscription_preview_schema,
    switch_subscription_schema,
)
from .serializers.checkout import CheckoutOutSerializer, CheckoutSerializer
from .serializers.customer_portal import CustomerPortalOutSerializer
from .serializers.plan import PlanSerializer
from .serializers.subscriptions import (
    CancelSubscriptionSerializer,
    PreviewSubscriptionSwitchOutSerializer,
    PreviewSubscriptionSwitchSerializer,
    RenewSubscriptionSerializer,
    SubscriptionSerializer,
    SubscriptionSwitchOutSerializer,
    SubscriptionSwitchSerializer,
)
from .serializers.usage import QuotaSnapshotSerializer


def _absolute_url_from_setting(request, setting_name: str) -> str:
    return request.build_absolute_uri(reverse(getattr(settings, setting_name)))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_quotas(request):
    """Return the authenticated user's quota snapshot."""
    snapshot = QuotaService.snapshot(request.user)
    return Response(QuotaSnapshotSerializer(snapshot).data)


class PlanListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PlanSerializer
    queryset = PlanService.list_public_with_pricing()
    filterset_class = PlanFilter


@checkout_schema
class CheckoutView(GenericAPIView):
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
                cancel_url=_absolute_url_from_setting(
                    request, "PAYMENTS_CHECKOUT_CANCEL_URL_NAME"
                ),
                success_url=_absolute_url_from_setting(
                    request, "PAYMENTS_CHECKOUT_SUCCESS_URL_NAME"
                ),
            )
        )
        out_serializer = CheckoutOutSerializer({"checkout_url": checkout_session.url})
        return Response(out_serializer.data)


@customer_portal_schema
class CustomerPortalView(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        dto = CreateCustomerPortalDTO(
            user=request.user,
            return_url=_absolute_url_from_setting(
                request, "PAYMENTS_CUSTOMER_PORTAL_RETURN_URL_NAME"
            ),
        )
        portal_session = StripeCustomerPortalService.create_customer_portal_session(dto)
        out_serializer = CustomerPortalOutSerializer({"portal_url": portal_session.url})
        return Response(out_serializer.data)


@cancel_subscription_schema
class CancelSubscriptionView(GenericAPIView):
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
class SwitchSubscriptionView(GenericAPIView):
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
class SwitchSubscriptionPreviewView(GenericAPIView):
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
class CurrentSubscriptionView(GenericAPIView):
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
class RenewSubscriptionView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RenewSubscriptionSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        StripeSubscriptionService.renew_subscription(
            serializer.validated_data["current_subscription"]
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
