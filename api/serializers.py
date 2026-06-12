"""API serializers for trip quote requests and responses."""

from __future__ import annotations

from rest_framework import serializers

from services.routing_service import LocationInput


class LocationSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=255)
    latitude = serializers.FloatField(required=False, min_value=-90, max_value=90)
    longitude = serializers.FloatField(required=False, min_value=-180, max_value=180)

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        has_lat = "latitude" in attrs
        has_lon = "longitude" in attrs
        if has_lat != has_lon:
            raise serializers.ValidationError("latitude and longitude must be provided together.")
        return attrs

    def to_location_input(self) -> LocationInput:
        data = self.validated_data
        return LocationInput(
            label=data["label"],
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
        )


class TripQuoteRequestSerializer(serializers.Serializer):
    origin = LocationSerializer()
    destination = LocationSerializer()

    def locations(self) -> tuple[LocationInput, LocationInput]:
        origin_serializer = LocationSerializer(data=self.validated_data["origin"])
        destination_serializer = LocationSerializer(data=self.validated_data["destination"])
        origin_serializer.is_valid(raise_exception=True)
        destination_serializer.is_valid(raise_exception=True)
        return origin_serializer.to_location_input(), destination_serializer.to_location_input()


class FuelStopSerializer(serializers.Serializer):
    name = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    fuel_price = serializers.DecimalField(max_digits=7, decimal_places=4)
    distance_from_start = serializers.FloatField()
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()


class TripQuoteResponseSerializer(serializers.Serializer):
    origin = serializers.CharField()
    destination = serializers.CharField()
    distance_miles = serializers.FloatField()
    estimated_fuel_gallons = serializers.DecimalField(max_digits=9, decimal_places=2)
    estimated_total_fuel_cost = serializers.DecimalField(max_digits=10, decimal_places=2)
    cost_comparison = serializers.DictField()
    fuel_stops = FuelStopSerializer(many=True)
    route = serializers.DictField()
