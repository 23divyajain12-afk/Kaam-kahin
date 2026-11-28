"""Location reverse-geocoding & area search with manual fallback."""

from __future__ import annotations

import math

import httpx

from app import config

# Built-in Pune / Maharashtra locality fallback for offline / no-key mode
KNOWN_AREAS = [
    {"area": "Hinjewadi", "city": "Pune", "lat": 18.5913, "lng": 73.7389},
    {"area": "Wakad", "city": "Pune", "lat": 18.5987, "lng": 73.7688},
    {"area": "Baner", "city": "Pune", "lat": 18.5590, "lng": 73.7868},
    {"area": "Balewadi", "city": "Pune", "lat": 18.5762, "lng": 73.7679},
    {"area": "Aundh", "city": "Pune", "lat": 18.5580, "lng": 73.8075},
    {"area": "Kothrud", "city": "Pune", "lat": 18.5074, "lng": 73.8077},
    {"area": "Shivajinagar", "city": "Pune", "lat": 18.5308, "lng": 73.8475},
    {"area": "Pimpri", "city": "Pune", "lat": 18.6298, "lng": 73.7997},
    {"area": "Chinchwad", "city": "Pune", "lat": 18.6279, "lng": 73.7864},
    {"area": "Hadapsar", "city": "Pune", "lat": 18.5089, "lng": 73.9260},
    {"area": "Kharadi", "city": "Pune", "lat": 18.5538, "lng": 73.9477},
    {"area": "Viman Nagar", "city": "Pune", "lat": 18.5679, "lng": 73.9143},
    {"area": "Katraj", "city": "Pune", "lat": 18.4529, "lng": 73.8652},
    {"area": "Warje", "city": "Pune", "lat": 18.4865, "lng": 73.7968},
    {"area": "Sus", "city": "Pune", "lat": 18.5450, "lng": 73.7520},
]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


async def reverse_geocode(lat: float, lng: float) -> dict:
    if config.GEOCODING_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                if config.GEOCODING_PROVIDER.lower() == "google":
                    resp = await client.get(
                        "https://maps.googleapis.com/maps/api/geocode/json",
                        params={"latlng": f"{lat},{lng}", "key": config.GEOCODING_API_KEY},
                    )
                    data = resp.json()
                    if data.get("results"):
                        first = data["results"][0]
                        comps = first.get("address_components", [])
                        area = next(
                            (c["long_name"] for c in comps if "sublocality" in c["types"] or "neighborhood" in c["types"]),
                            "",
                        )
                        city = next(
                            (c["long_name"] for c in comps if "locality" in c["types"]),
                            "",
                        )
                        return {
                            "area": area or city,
                            "city": city,
                            "address": first.get("formatted_address", ""),
                            "lat": lat,
                            "lng": lng,
                            "source": "provider",
                        }
        except Exception:
            pass

    # Fallback: nearest known locality if within 25 km, else manual_required
    nearest = min(KNOWN_AREAS, key=lambda a: _haversine_km(lat, lng, a["lat"], a["lng"]))
    dist = _haversine_km(lat, lng, nearest["lat"], nearest["lng"])
    if dist <= 25.0:
        return {
            "area": nearest["area"],
            "city": nearest["city"],
            "address": f"{nearest['area']}, {nearest['city']}",
            "lat": lat,
            "lng": lng,
            "source": "fallback",
        }
    return {
        "area": "",
        "city": "",
        "address": "",
        "lat": lat,
        "lng": lng,
        "source": "manual_required",
    }


async def search_locations(query: str) -> list[dict]:
    q = query.strip().lower()
    if not q:
        return KNOWN_AREAS[:8]

    matches = [
        item
        for item in KNOWN_AREAS
        if q in item["area"].lower() or q in item["city"].lower()
    ]
    return matches
