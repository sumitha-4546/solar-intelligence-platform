"""DRF Serializers for request validation and API documentation."""

from __future__ import annotations

from rest_framework import serializers


class WeightsInputSerializer(serializers.Serializer):
    solar = serializers.FloatField(min_value=0.0, max_value=1.0)
    area = serializers.FloatField(min_value=0.0, max_value=1.0)
    grid = serializers.FloatField(min_value=0.0, max_value=1.0)
    slope = serializers.FloatField(min_value=0.0, max_value=1.0)
    infrastructure = serializers.FloatField(min_value=0.0, max_value=1.0)


class AnalyzeRequestSerializer(serializers.Serializer):
    weights = serializers.JSONField(required=True)
    name = serializers.CharField(max_length=150, required=False, allow_blank=True, allow_null=True)
    preview = serializers.BooleanField(required=False, default=False)
    update_active_weights = serializers.BooleanField(required=False, default=True)


class SiteImportSerializer(serializers.Serializer):
    file = serializers.FileField()
    recalculate = serializers.BooleanField(required=False, default=True)


class AiAdvisorRequestSerializer(serializers.Serializer):
    run_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    refresh = serializers.BooleanField(required=False, default=False)
