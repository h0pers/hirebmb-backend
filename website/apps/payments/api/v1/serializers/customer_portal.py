from rest_framework import serializers


class CustomerPortalOutSerializer(serializers.Serializer):
    portal_url = serializers.URLField()
