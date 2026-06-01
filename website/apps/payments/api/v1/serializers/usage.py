from rest_framework import serializers


class MetricUsageSerializer(serializers.Serializer):
    """Wire format for one metric. Reads MetricUsageDTO fields + @property values directly."""

    metric = serializers.CharField()
    metric_label = serializers.CharField()
    period = serializers.CharField()
    period_label = serializers.CharField()
    period_count = serializers.IntegerField()
    limit = serializers.IntegerField(allow_null=True)
    used = serializers.IntegerField()
    remaining = serializers.IntegerField(allow_null=True)
    percent_used = serializers.IntegerField(allow_null=True)
    is_unlimited = serializers.BooleanField()
    is_blocked = serializers.BooleanField()
    is_exhausted = serializers.BooleanField()
    period_start = serializers.DateTimeField(allow_null=True)
    period_end = serializers.DateTimeField(allow_null=True)
    seconds_until_reset = serializers.IntegerField(allow_null=True)


class QuotaSnapshotSerializer(serializers.Serializer):
    """Full quota state response: server time and per-metric usage."""

    server_time = serializers.DateTimeField()
    metrics = MetricUsageSerializer(many=True)
