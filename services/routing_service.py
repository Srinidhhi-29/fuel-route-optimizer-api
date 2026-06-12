"""Routing provider integration with Redis-backed response caching."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

import polyline
import requests
from django.conf import settings
from django.core.cache import cache

from services.geospatial_service import GeospatialService
from services.types import Coordinate, RouteResult


class RoutingProviderError(RuntimeError):
    """Raised when a routing provider cannot produce a route."""


class RoutingProviderQuotaExceeded(RoutingProviderError):
    """Raised when the routing provider reports quota exhaustion."""


@dataclass(frozen=True, slots=True)
class LocationInput:
    label: str
    latitude: float | None = None
    longitude: float | None = None

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None


class OpenRouteServiceClient:
    """Small ORS client for directions and optional geocoding."""

    def __init__(self, api_key: str, base_url: str = settings.ORS_BASE_URL, timeout_seconds: float = 8.0) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def directions(self, origin: Coordinate, destination: Coordinate) -> dict[str, Any]:
        try:
            response = requests.post(
                f"{self.base_url}/v2/directions/driving-car/geojson",
                headers={"Authorization": self.api_key, "Content-Type": "application/json"},
                json={
                    "coordinates": [[origin[1], origin[0]], [destination[1], destination[0]]],
                    "instructions": False,
                    "preference": "fastest",
                    "units": "mi",
                },
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise RoutingProviderError(f"OpenRouteService directions request failed: {exc}") from exc
        if response.status_code >= 400:
            raise RoutingProviderError(f"OpenRouteService directions failed: {response.status_code} {response.text[:200]}")
        return response.json()

    def geocode(self, query: str) -> Coordinate:
        try:
            response = requests.get(
                f"{self.base_url}/geocode/search",
                headers={"Authorization": self.api_key},
                params={"text": query, "boundary.country": "USA", "size": 1},
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise RoutingProviderError(f"OpenRouteService geocoding request failed: {exc}") from exc
        if response.status_code == 403 and "Quota exceeded" in response.text:
            raise RoutingProviderQuotaExceeded("OpenRouteService quota exceeded.")
        if response.status_code >= 400:
            raise RoutingProviderError(f"OpenRouteService geocoding failed: {response.status_code} {response.text[:200]}")
        data = response.json()
        features = data.get("features") or []
        if not features:
            raise RoutingProviderError(f"No geocoding result found for {query!r}.")
        lon, lat = features[0]["geometry"]["coordinates"]
        return lat, lon


class RoutingService:
    """Application routing service with deterministic cache keys."""

    def __init__(
        self,
        provider: OpenRouteServiceClient | None = None,
        geospatial_service: GeospatialService | None = None,
        cache_ttl_seconds: int = settings.ROUTE_CACHE_TTL_SECONDS,
    ) -> None:
        if not settings.ORS_API_KEY and provider is None:
            raise RoutingProviderError("ORS_API_KEY is required unless a provider is injected.")
        self.provider = provider or OpenRouteServiceClient(settings.ORS_API_KEY)
        self.geospatial_service = geospatial_service or GeospatialService()
        self.cache_ttl_seconds = cache_ttl_seconds

    def get_route(self, origin: LocationInput, destination: LocationInput) -> RouteResult:
        origin_coord = self._resolve_location(origin)
        destination_coord = self._resolve_location(destination)
        cache_key = self._cache_key(origin_coord, destination_coord)
        cached = cache.get(cache_key)
        if cached:
            return RouteResult(cache_key=cache_key, **cached)

        raw_route = self.provider.directions(origin_coord, destination_coord)
        result = self._parse_ors_route(raw_route, origin.label, destination.label, cache_key)
        cache.set(cache_key, self._serializable(result), timeout=self.cache_ttl_seconds)
        return result

    def _resolve_location(self, location: LocationInput) -> Coordinate:
        if location.has_coordinates:
            return float(location.latitude), float(location.longitude)

        geocode_key = f"geocode:{hashlib.sha256(location.label.lower().strip().encode()).hexdigest()}"
        cached = cache.get(geocode_key)
        if cached:
            return tuple(cached)  # type: ignore[return-value]
        coordinate = self.provider.geocode(location.label)
        cache.set(geocode_key, coordinate, timeout=30 * 24 * 60 * 60)
        return coordinate

    def _parse_ors_route(self, raw_route: dict[str, Any], origin: str, destination: str, cache_key: str) -> RouteResult:
        feature = raw_route["features"][0]
        coordinates = [(lat, lon) for lon, lat in feature["geometry"]["coordinates"]]
        distance_miles = feature["properties"]["summary"]["distance"]
        encoded = polyline.encode(coordinates, precision=5)
        geojson = self.geospatial_service.route_geojson(coordinates)
        return RouteResult(
            origin=origin,
            destination=destination,
            distance_miles=float(distance_miles),
            polyline=encoded,
            coordinates=coordinates,
            geojson=geojson,
            cache_key=cache_key,
        )

    def _cache_key(self, origin: Coordinate, destination: Coordinate) -> str:
        payload = json.dumps({"origin": origin, "destination": destination}, sort_keys=True)
        return f"route:{hashlib.sha256(payload.encode()).hexdigest()}"

    def _serializable(self, result: RouteResult) -> dict[str, Any]:
        return {
            "origin": result.origin,
            "destination": result.destination,
            "distance_miles": result.distance_miles,
            "polyline": result.polyline,
            "coordinates": result.coordinates,
            "geojson": result.geojson,
        }
