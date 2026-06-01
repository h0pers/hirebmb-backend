from datetime import datetime

from apps.core.tracking.events import EventName, TrackingData
from apps.core.tracking.service import TrackingService
from apps.payments.models import Price, Subscription


class SubscriptionTrackingData(TrackingData):
    subscription_name: str
    subscription_status: str
    subscription_price_label: str
    subscription_period_end: datetime | None


def _build_tracking_data(subscription: Subscription) -> SubscriptionTrackingData:
    item = subscription.items.select_related("price__product").first()
    return SubscriptionTrackingData(
        subscription_name=str(item.price.product),
        subscription_status=subscription.get_status_display(),
        subscription_price_label=str(item.price.amount),
        subscription_period_end=subscription.current_period_end,
    )


def _identify(subscription: Subscription, tracking: SubscriptionTrackingData) -> None:
    user = subscription.customer.user
    TrackingService.identify(
        user_id=str(user.pk),
        email=user.email,
        traits=tracking,
    )


def track_subscription_started(subscription: Subscription) -> None:
    user = subscription.customer.user
    tracking = _build_tracking_data(subscription)
    TrackingService.track(
        name=EventName.SUBSCRIPTION_STARTED,
        user_id=str(user.pk),
        email=user.email,
        properties=tracking,
    )
    _identify(subscription, tracking)


def track_subscription_cancelled(subscription: Subscription) -> None:
    user = subscription.customer.user
    tracking = _build_tracking_data(subscription)
    TrackingService.track(
        name=EventName.SUBSCRIPTION_CANCELLED,
        user_id=str(user.pk),
        email=user.email,
        properties=tracking,
    )
    _identify(subscription, tracking)


def track_subscription_switched(subscription: Subscription, new_price: Price) -> None:
    user = subscription.customer.user
    tracking = _build_tracking_data(subscription)
    TrackingService.track(
        name=EventName.SUBSCRIPTION_SWITCHED,
        user_id=str(user.pk),
        email=user.email,
        properties={"new_price_id": new_price.stripe_price_id},
    )
    _identify(subscription, tracking)


def track_subscription_renewed(subscription: Subscription) -> None:
    user = subscription.customer.user
    tracking = _build_tracking_data(subscription)
    TrackingService.track(
        name=EventName.SUBSCRIPTION_RENEWED,
        user_id=str(user.pk),
        email=user.email,
        properties=tracking,
    )
    _identify(subscription, tracking)
