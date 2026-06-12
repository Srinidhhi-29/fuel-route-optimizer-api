"""Geospatial utilities used by routing and fuel optimization."""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt

from geopy.distance import geodesic
from shapely.geometry import LineString, Point, mapping

from services.types import Coordinate

MILES_PER_DEGREE_LAT = 69.0


def haversine_miles(a: Coordinate, b: Coordinate) -> float:
    """Return great-circle distance in miles."""

    lat1, lon1 = map(radians, a)
    lat2, lon2 = map(radians, b)
    d_lat = lat2 - lat1
    d_lon = lon2 - lon1
    root = sin(d_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(d_lon / 2) ** 2
    return 3958.7613 * 2 * asin(sqrt(root))


@dataclass(slots=True)
class RouteMeasure:
    coordinates: list[Coordinate]
    cumulative_miles: list[float]
    line: LineString

    @property
    def distance_miles(self) -> float:
        return self.cumulative_miles[-1] if self.cumulative_miles else 0.0


class GeospatialService:
    """Route geometry helpers that are deterministic and easy to unit test."""

    def build_measure(self, coordinates: list[Coordinate]) -> RouteMeasure:
        if len(coordinates) < 2:
            raise ValueError("A route requires at least two coordinates.")

        cumulative = [0.0]
        for start, end in zip(coordinates, coordinates[1:]):
            cumulative.append(cumulative[-1] + geodesic(start, end).miles)

        # Shapely expects x/y, so store as longitude/latitude.
        line = LineString([(lon, lat) for lat, lon in coordinates])
        return RouteMeasure(coordinates=coordinates, cumulative_miles=cumulative, line=line)

    def route_geojson(self, coordinates: list[Coordinate]) -> dict[str, object]:
        line = LineString([(lon, lat) for lat, lon in coordinates])
        return {"type": "Feature", "geometry": mapping(line), "properties": {}}

    def project_to_route(self, route: RouteMeasure, point: Coordinate) -> tuple[float, float]:
        """Return approximate mile marker and deviation for a coordinate."""

        point_geom = Point(point[1], point[0])
        best_segment_index = 0
        best_projected = Point(route.coordinates[0][1], route.coordinates[0][0])
        best_distance = float("inf")

        for index, (start, end) in enumerate(zip(route.coordinates, route.coordinates[1:])):
            segment = LineString([(start[1], start[0]), (end[1], end[0])])
            projected = segment.interpolate(segment.project(point_geom))
            distance = point_geom.distance(projected)
            if distance < best_distance:
                best_distance = distance
                best_segment_index = index
                best_projected = projected

        start_miles = route.cumulative_miles[best_segment_index]
        segment_start = route.coordinates[best_segment_index]
        projected_coord = (best_projected.y, best_projected.x)
        mile_marker = start_miles + haversine_miles(segment_start, projected_coord)
        deviation = haversine_miles(point, projected_coord)
        return mile_marker, deviation

    def corridor_bbox(self, coordinates: list[Coordinate], buffer_miles: float) -> tuple[float, float, float, float]:
        lats = [lat for lat, _ in coordinates]
        lons = [lon for _, lon in coordinates]
        lat_padding = buffer_miles / MILES_PER_DEGREE_LAT
        lon_padding = buffer_miles / max(MILES_PER_DEGREE_LAT * 0.55, 1)
        return (
            min(lats) - lat_padding,
            min(lons) - lon_padding,
            max(lats) + lat_padding,
            max(lons) + lon_padding,
        )

    def coordinate_at_mile(self, route: RouteMeasure, mile: float) -> Coordinate:
        index = max(0, min(bisect_left(route.cumulative_miles, mile), len(route.coordinates) - 1))
        return route.coordinates[index]
