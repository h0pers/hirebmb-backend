from allauth.account.internal.flows.email_verification import (
    send_verification_email_to_address,
)
from allauth.account.models import EmailAddress
from django.db import transaction


def request_email_change(request, user, email: str) -> EmailAddress:
    """
    Creates a pending (unverified, non-primary) EmailAddress for the new email and
    sends a verification email. Only deletes a prior pending change - never touches
    the primary address. allauth's add_new_email() uses get_new() which has no
    primary=False guard, so it can delete an unverified primary email.
    """
    with transaction.atomic():
        EmailAddress.objects.filter(user=user, verified=False, primary=False).delete()
        pending = EmailAddress.objects.create(user=user, email=email.lower())
    send_verification_email_to_address(request, pending)
    return pending
