from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status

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

_TAGS = ["Payments"]

_stripe_error = OpenApiResponse(
    description="Payment provider unavailable (Stripe error)"
)
_no_subscription = OpenApiResponse(description="No active subscription found")

product_list_schema = extend_schema_view(
    get=extend_schema(
        summary="List products",
        description="Returns all active products with their available prices.",
        tags=_TAGS,
        responses={status.HTTP_200_OK: ProductSerializer(many=True)},
    )
)

checkout_schema = extend_schema_view(
    post=extend_schema(
        summary="Create checkout session",
        description="Creates a Stripe Checkout session for a new subscription.",
        tags=_TAGS,
        request=CheckoutSerializer,
        responses={
            status.HTTP_200_OK: CheckoutOutSerializer,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="User already has an active subscription"
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

customer_portal_schema = extend_schema_view(
    post=extend_schema(
        summary="Create billing portal session",
        description="Creates a Stripe Billing Portal session for managing the subscription.",
        tags=_TAGS,
        responses={
            status.HTTP_200_OK: CustomerPortalOutSerializer,
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

current_subscription_schema = extend_schema_view(
    get=extend_schema(
        summary="Get current subscription",
        description="Returns the authenticated user's active subscription.",
        tags=_TAGS,
        responses={
            status.HTTP_200_OK: SubscriptionSerializer,
            status.HTTP_404_NOT_FOUND: _no_subscription,
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

cancel_subscription_schema = extend_schema_view(
    post=extend_schema(
        summary="Cancel subscription",
        description="Schedules the active subscription to cancel at the end of the billing period.",
        tags=_TAGS,
        request=CancelSubscriptionSerializer,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(
                description="Subscription cancelled"
            ),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Subscription already cancelled"
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

renew_subscription_schema = extend_schema_view(
    post=extend_schema(
        summary="Renew subscription",
        description="Reactivates a subscription that was scheduled for cancellation.",
        tags=_TAGS,
        request=RenewSubscriptionSerializer,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(
                description="Subscription renewed"
            ),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Subscription is already active"
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

switch_subscription_schema = extend_schema_view(
    post=extend_schema(
        summary="Switch subscription plan",
        description=(
            "Immediately switches the active subscription to a different price/plan. "
            "When the new plan requires 3D Secure authentication the response includes "
            "`client_secret`; pass it to `stripe.handleNextAction()` on the frontend."
        ),
        tags=_TAGS,
        request=SubscriptionSwitchSerializer,
        responses={
            status.HTTP_200_OK: SubscriptionSwitchOutSerializer,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Already on this plan"
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)

switch_subscription_preview_schema = extend_schema_view(
    get=extend_schema(
        summary="Preview subscription switch",
        description="Returns a proration preview before switching to a different plan.",
        tags=_TAGS,
        parameters=[
            OpenApiParameter(
                name="price_id",
                location=OpenApiParameter.QUERY,
                type=OpenApiTypes.STR,
                required=True,
                description="Stripe price ID of the target plan.",
            ),
        ],
        request=PreviewSubscriptionSwitchSerializer,
        responses={
            status.HTTP_200_OK: PreviewSubscriptionSwitchOutSerializer,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Already on this plan"
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: _stripe_error,
        },
    )
)
