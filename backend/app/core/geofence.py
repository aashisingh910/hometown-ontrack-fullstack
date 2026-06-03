import math


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Returns distance in meters between two GPS coordinates."""
    R = 6_371_000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def is_within_geofence(
    user_lat: float,
    user_lon: float,
    store_lat: float,
    store_lon: float,
    radius_meters: float,
) -> tuple[bool, float]:
    """Returns (is_inside, distance_meters)."""
    dist = haversine_distance(user_lat, user_lon, store_lat, store_lon)
    return dist <= radius_meters, round(dist, 1)
