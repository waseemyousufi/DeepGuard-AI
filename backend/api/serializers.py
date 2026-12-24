"""Validate request options. CSV schema checks belong to engine.read_flows."""

from rest_framework import serializers

import engine
from .scoring import EXPERIMENT, SOURCES


class ModelSelection(serializers.Serializer):
    model = serializers.ChoiceField(choices=list(engine.MODEL_FILES), default=EXPERIMENT["primary"])


class BundledSelection(ModelSelection):
    source = serializers.ChoiceField(choices=list(SOURCES), default="test")


class DecisionQuery(BundledSelection):
    action = serializers.ChoiceField(choices=engine.ACTIONS, required=False)
    page = serializers.IntegerField(min_value=1, max_value=engine.MAX_ROWS, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=1000, default=10)


class Upload(ModelSelection):
    file = serializers.FileField()

    def validate_file(self, value):
        if value.size > engine.MAX_BYTES:
            raise serializers.ValidationError("Choose a CSV of at most 36 MiB.")
        return value
