"""Fuel station lookup with a warm in-process spatial cache."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from threading import Lock
from typing import Iterable

try:
    from scipy.spatial import cKDTree
except Exception:  # pragma: no cover - exercised only when scipy is unavailable.
    cKDTree = None

from apps.fuel.models import FuelStation
from services.geospatial_service import GeospatialService, haversine_miles
from services.state_bounds import US_STATES
from services.types import Coordinate, StationCandidate


@dataclass(frozen=True, slots=True)
class _StationPoint:
    id: int
    name: str
    address: str
    city: str
    state: str
    price: Decimal
    coordinate: Coordinate


class FuelStationRepository:
    """Repository abstraction over PostGIS plus an optional cKDTree hot cache."""

    def __init__(self, geospatial_service: GeospatialService | None = None) -> None:
        self.geospatial_service = geospatial_service or GeospatialService()
        self._lock = Lock()
        self._points: list[_StationPoint] = []
        self._tree: object | None = None

    def warm(self) -> None:
        """Load geocoded stations into memory and build an O(log n) spatial index."""

        with self._lock:
            if self._points:
                return
            stations = FuelStation.objects.exclude(location__isnull=True).filter(state__in=US_STATES).only(
                "id", "name", "address", "city", "state", "retail_price", "location"
            )
            self._points = [
                _StationPoint(
                    id=station.id,
                    name=station.name,
                    address=station.address,
                    city=station.city,
                    state=station.state,
                    price=station.retail_price,
                    coordinate=(station.location.y, station.location.x),
                )
                for station in stations
            ]
            if cKDTree and self._points:
                self._tree = cKDTree([(p.coordinate[0], p.coordinate[1]) for p in self._points])

    def candidates_near_route(
        self,
        route_coordinates: list[Coordinate],
        corridor_miles: float,
        limit: int = 500,
    ) -> list[StationCandidate]:
        """Return stations inside the route corridor ordered by route position and price."""

        self.warm()
        route = self.geospatial_service.build_measure(route_coordinates)
        min_lat, min_lon, max_lat, max_lon = self.geospatial_service.corridor_bbox(route_coordinates, corridor_miles)
        bbox_points = [
            station
            for station in self._points
            if min_lat <= station.coordinate[0] <= max_lat and min_lon <= station.coordinate[1] <= max_lon
        ]

        candidates: list[StationCandidate] = []
        for station in bbox_points:
            mile_marker, deviation = self.geospatial_service.project_to_route(route, station.coordinate)
            if deviation <= corridor_miles:
                candidates.append(
                    StationCandidate(
                        id=station.id,
                        name=station.name,
                        address=station.address,
                        city=station.city,
                        state=station.state,
                        fuel_price=station.price,
                        latitude=station.coordinate[0],
                        longitude=station.coordinate[1],
                        distance_from_start=mile_marker,
                        deviation_miles=deviation,
                    )
                )

        candidates.sort(key=lambda item: (item.distance_from_start, item.fuel_price, item.deviation_miles))
        return candidates[:limit]

    def from_iterable(self, stations: Iterable[StationCandidate]) -> None:
        """Test helper for injecting deterministic stations without a database."""

        with self._lock:
            self._points = [
                _StationPoint(
                    id=station.id,
                    name=station.name,
                    address=station.address,
                    city=station.city,
                    state=station.state,
                    price=station.fuel_price,
                    coordinate=(station.latitude, station.longitude),
                )
                for station in stations
            ]
            self._tree = cKDTree([(p.coordinate[0], p.coordinate[1]) for p in self._points]) if cKDTree else None

    def nearest_to(self, coordinate: Coordinate, radius_miles: float) -> list[_StationPoint]:
        self.warm()
        if not self._points:
            return []
        if not self._tree:
            return [p for p in self._points if haversine_miles(coordinate, p.coordinate) <= radius_miles]

        radius_degrees = radius_miles / 69.0
        indexes = self._tree.query_ball_point((coordinate[0], coordinate[1]), radius_degrees)
        return [self._points[index] for index in indexes if haversine_miles(coordinate, self._points[index].coordinate) <= radius_miles]
