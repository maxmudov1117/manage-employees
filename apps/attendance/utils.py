"""Geofence yordamchilari."""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6371000  # Yer radiusi (metr)


def haversine_distance(lat1, lon1, lat2, lon2):
    """Ikki nuqta orasidagi masofa (metrda)."""
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


def check_geofence(branch, latitude, longitude):
    """Xodim filial radiusi ichidami? (distance_m, within) qaytaradi."""
    if branch is None:
        return None, False
    distance = haversine_distance(
        branch.latitude, branch.longitude, latitude, longitude
    )
    return round(distance, 2), distance <= branch.radius_meters
