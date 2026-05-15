from allauth.account.forms import ChangeEmailForm
from allauth.account.models import EmailAddress
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import DestroyAPIView, GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.api.throttling import ManageEmailThrottle
from apps.authentication.services import request_email_change

from .serializers import EmailAddressSerializer


class ChangeEmailAddressView(GenericAPIView):
    """Requests an email change. Sends a verification email to the new address."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ManageEmailThrottle]
    serializer_class = EmailAddressSerializer

    def post(self, request):
        form = ChangeEmailForm(data=request.data, email=request.user.email)
        if not form.is_valid():
            raise ValidationError(form.errors)

        email = form.cleaned_data["email"]
        pending = request_email_change(request, request.user, email)
        serializer = self.get_serializer(pending)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CancelEmailChangeView(DestroyAPIView):
    """Cancels a pending email change."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EmailAddress.objects.filter(
            user=self.request.user, verified=False, primary=False
        )

    def perform_destroy(self, instance):
        instance.remove()
