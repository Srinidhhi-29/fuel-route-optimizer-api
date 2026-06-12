"""Approximate state bounding boxes used to reject bad geocoding matches."""

from __future__ import annotations

STATE_BOUNDS: dict[str, tuple[float, float, float, float]] = {
    "AL": (30.1, -88.6, 35.1, -84.8),
    "AR": (33.0, -94.7, 36.6, -89.6),
    "AZ": (31.2, -115.0, 37.1, -109.0),
    "CA": (32.4, -124.5, 42.1, -114.1),
    "CO": (36.9, -109.2, 41.1, -102.0),
    "FL": (24.4, -87.7, 31.1, -79.8),
    "GA": (30.3, -85.7, 35.1, -80.7),
    "IA": (40.3, -96.7, 43.6, -90.1),
    "ID": (42.0, -117.3, 49.1, -111.0),
    "IL": (36.9, -91.6, 42.6, -87.0),
    "IN": (37.7, -88.2, 41.8, -84.7),
    "KS": (36.9, -102.1, 40.1, -94.5),
    "KY": (36.4, -89.7, 39.2, -81.9),
    "LA": (28.8, -94.1, 33.1, -88.7),
    "MI": (41.6, -90.5, 48.4, -82.1),
    "MN": (43.4, -97.3, 49.4, -89.4),
    "MO": (35.9, -95.8, 40.7, -89.0),
    "MS": (30.1, -91.8, 35.1, -88.0),
    "MT": (44.3, -116.2, 49.1, -104.0),
    "NC": (33.8, -84.4, 36.7, -75.3),
    "ND": (45.8, -104.1, 49.1, -96.5),
    "NE": (39.9, -104.1, 43.1, -95.2),
    "NM": (31.2, -109.1, 37.1, -103.0),
    "NV": (35.0, -120.1, 42.1, -114.0),
    "OH": (38.3, -84.9, 42.4, -80.5),
    "OK": (33.6, -103.1, 37.1, -94.4),
    "OR": (41.9, -124.7, 46.4, -116.4),
    "PA": (39.6, -80.6, 42.6, -74.6),
    "SC": (32.0, -83.4, 35.3, -78.5),
    "SD": (42.4, -104.1, 45.9, -96.4),
    "TN": (34.9, -90.4, 36.8, -81.6),
    "TX": (25.7, -106.7, 36.6, -93.5),
    "UT": (36.9, -114.1, 42.1, -109.0),
    "VA": (36.5, -83.8, 39.5, -75.2),
    "WA": (45.5, -124.9, 49.1, -116.8),
    "WI": (42.4, -92.9, 47.2, -86.7),
    "WV": (37.1, -82.7, 40.7, -77.6),
    "WY": (40.9, -111.2, 45.1, -104.0),
}

US_STATES = frozenset(STATE_BOUNDS.keys())


def coordinate_in_state(latitude: float, longitude: float, state: str) -> bool:
    """Return whether a coordinate is inside an approximate state bounding box."""

    bounds = STATE_BOUNDS.get(state.upper())
    if bounds is None:
        return True
    min_lat, min_lon, max_lat, max_lon = bounds
    return min_lat <= latitude <= max_lat and min_lon <= longitude <= max_lon
