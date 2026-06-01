from apps.core.exceptions import AppError


class PaymentError(AppError):
    """Base for payments-domain exceptions."""
