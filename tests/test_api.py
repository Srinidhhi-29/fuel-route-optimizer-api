from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from api.views import TripQuoteView
from services.fuel_optimizer import FuelOptimizationError


pytestmark = pytest.mark.django_db


class FakeTripQuoteService:
    def quote(self, origin, destination):  # type: ignore[no-untyped-def]
        return {
            "origin": origin.label,
            "destination": destination.label,
            "distance_miles": 612.4,
            "estimated_fuel_gallons": Decimal("61.24"),
            "estimated_total_fuel_cost": Decimal("201.15"),
            "cost_comparison": {
                "naive_total_fuel_cost": Decimal("225.00"),
                "estimated_savings": Decimal("23.85"),
            },
            "fuel_stops": [
                {
                    "name": "Pilot",
                    "city": "Amarillo",
                    "state": "TX",
                    "fuel_price": Decimal("3.0100"),
                    "distance_from_start": 430.2,
                    "latitude": 35.1,
                    "longitude": -101.8,
                }
            ],
            "route": {
                "polyline": "_p~iF~ps|U_ulLnnqC",
                "geojson": {"type": "Feature", "geometry": {"type": "LineString", "coordinates": []}, "properties": {}},
            },
        }


class FailingTripQuoteService:
    def quote(self, origin, destination):  # type: ignore[no-untyped-def]
        raise FuelOptimizationError("No feasible fuel stop sequence satisfies the 500 mile vehicle range.")


def test_trip_quote_api_success(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(TripQuoteView, "service_class", FakeTripQuoteService)
    client = APIClient()

    response = client.post(
        reverse("trip-quote"),
        {
            "origin": {"label": "Denver, CO", "latitude": 39.7392, "longitude": -104.9903},
            "destination": {"label": "Dallas, TX", "latitude": 32.7767, "longitude": -96.7970},
        },
        format="json",
    )

    assert response.status_code == 200
    assert response.data["fuel_stops"][0]["city"] == "Amarillo"
    assert response.data["route"]["geojson"]["type"] == "Feature"


def test_trip_quote_api_no_nearby_stations(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(TripQuoteView, "service_class", FailingTripQuoteService)
    client = APIClient()

    response = client.post(
        reverse("trip-quote"),
        {
            "origin": {"label": "A", "latitude": 39.0, "longitude": -104.0},
            "destination": {"label": "B", "latitude": 32.0, "longitude": -96.0},
        },
        format="json",
    )

    assert response.status_code == 422


def test_invalid_coordinates_rejected() -> None:
    client = APIClient()

    response = client.post(
        reverse("trip-quote"),
        {
            "origin": {"label": "A", "latitude": 120, "longitude": -104.0},
            "destination": {"label": "B", "latitude": 32.0, "longitude": -96.0},
        },
        format="json",
    )

    assert response.status_code == 400
