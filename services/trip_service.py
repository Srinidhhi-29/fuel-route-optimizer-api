"""Trip quote orchestration service."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings

from apps.trips.models import TripQuote
from services.fuel_optimizer import FuelOptimizer
from services.routing_service import LocationInput, RoutingService
from services.station_repository import FuelStationRepository


class TripQuoteService:
    """Coordinates routing, fuel station lookup, and optimization."""

    def __init__(
        self,
        routing_service: RoutingService | None = None,
        optimizer: FuelOptimizer | None = None,
    ) -> None:
        self.routing_service = routing_service or RoutingService()
        self.optimizer = optimizer or FuelOptimizer(
            station_repository=FuelStationRepository(),
            max_range_miles=settings.FUEL_MAX_RANGE_MILES,
            fuel_economy_mpg=settings.FUEL_ECONOMY_MPG,
            corridor_miles=settings.FUEL_CORRIDOR_MILES,
        )

    def quote(self, origin: LocationInput, destination: LocationInput) -> dict[str, Any]:
        route = self.routing_service.get_route(origin, destination)
        fuel_plan = self.optimizer.optimize(route.coordinates, route.distance_miles)

        response = {
            "origin": route.origin,
            "destination": route.destination,
            "distance_miles": round(route.distance_miles, 2),
            "estimated_fuel_gallons": fuel_plan.estimated_fuel_gallons,
            "estimated_total_fuel_cost": fuel_plan.estimated_total_cost,
            "cost_comparison": {
                "naive_total_fuel_cost": fuel_plan.naive_total_cost,
                "estimated_savings": fuel_plan.naive_total_cost - fuel_plan.estimated_total_cost,
            },
            "fuel_stops": [
                {
                    "name": stop.name,
                    "city": stop.city,
                    "state": stop.state,
                    "fuel_price": stop.fuel_price,
                    "distance_from_start": round(stop.distance_from_start, 2),
                    "latitude": stop.latitude,
                    "longitude": stop.longitude,
                }
                for stop in fuel_plan.stops
            ],
            "route": {"polyline": route.polyline, "geojson": route.geojson},
        }

        TripQuote.objects.create(
            origin_label=route.origin,
            destination_label=route.destination,
            distance_miles=Decimal(str(response["distance_miles"])),
            estimated_fuel_gallons=fuel_plan.estimated_fuel_gallons,
            estimated_total_fuel_cost=fuel_plan.estimated_total_cost,
            stop_count=len(fuel_plan.stops),
            route_cache_key=route.cache_key,
        )
        return response
