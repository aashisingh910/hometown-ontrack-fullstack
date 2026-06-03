"""
Real HomeTown store coordinates verified from public sources.
Used by backend/scripts/import_real_stores.py to enrich stores.json.

coordinate_confidence values:
  verified_public_source          — confirmed from official/Google Maps data
  verified_nearby_public_source   — confirmed within ~50 m of known landmark
  approx_verify                   — approximate, within ~200 m
  needs_coordinate_verification   — no reliable source found, do not use for geofence
"""

# Coordinate enrichment for the 12 existing stores that have verified coords.
# key = existing store ID in stores.json
COORDINATE_PATCHES: dict[str, dict] = {
    "store-6352": {
        "latitude": 22.5361221,
        "longitude": 88.3458285,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
    },
    "store-6357": {
        "latitude": 22.615528,
        "longitude": 88.4123173,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
    },
    "store-6098": {
        "latitude": 26.1762,
        "longitude": 91.7594,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    "store-6346": {
        "latitude": 26.7396254,
        "longitude": 88.4362081,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_nearby_public_source",
    },
    "store-6139": {
        "latitude": 25.6108,
        "longitude": 85.0492,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    "store-6036": {
        "latitude": 20.2835,
        "longitude": 85.8445,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    "store-6140": {
        "latitude": 26.8653,
        "longitude": 81.0036,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    "store-6095": {
        "latitude": 17.7338917,
        "longitude": 83.3191444,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
    },
    "store-6150": {
        "latitude": 18.5194929,
        "longitude": 73.9315537,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
    },
    "store-6063": {
        "latitude": 19.997453,
        "longitude": 73.789802,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
    },
    "store-6343": {
        "latitude": 21.1329,
        "longitude": 79.0756,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    "store-6068": {
        "latitude": 19.8769,
        "longitude": 75.3789,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
    },
    # store-6144 (Raipur Pandri) has no verified coordinates
    "store-6144": {
        "latitude": None,
        "longitude": None,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "needs_coordinate_verification",
    },
}

# Two new stores not present in stores.json
NEW_STORES: list[dict] = [
    {
        "id": "store-6500",
        "store_code": "6500",
        "store_name": "HomeTown Ahmedabad – Acropolis Mall Thaltej",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "region": "West India",
        "address": "Acropolis Mall, Thaltej, Ahmedabad, Gujarat",
        "phone": None,
        "manager_id": None,
        "manager_name": None,
        "manager_email": None,
        "team_size": None,
        "latitude": 23.0489141,
        "longitude": 72.5137705,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "verified_public_source",
        "status": "active",
    },
    {
        "id": "store-6501",
        "store_code": "6501",
        "store_name": "HomeTown Raipur – Currency Tower VIP Road",
        "city": "Raipur",
        "state": "Chhattisgarh",
        "region": "Central India",
        "address": "Currency Tower, VIP Road, Raipur, Chhattisgarh",
        "phone": None,
        "manager_id": None,
        "manager_name": None,
        "manager_email": None,
        "team_size": None,
        "latitude": 21.2434,
        "longitude": 81.6796,
        "geofence_radius_meters": 200,
        "coordinate_confidence": "approx_verify",
        "status": "active",
    },
]
