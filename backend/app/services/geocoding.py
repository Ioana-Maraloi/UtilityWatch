import re
from dataclasses import dataclass
import httpx
from fastapi import HTTPException, status
from app.core.config import settings

# Bounding box aproximativ pentru Municipiul Bucuresti
BUCHAREST_LAT_MIN, BUCHAREST_LAT_MAX = 44.30, 44.58
BUCHAREST_LON_MIN, BUCHAREST_LON_MAX = 25.90, 26.30
BUCHAREST_CENTER_BIAS = "26.1025,44.4268"  # lon,lat

# Acceptam doar potriviri la nivel de strada, adresa exacta sau punct de interes (nu oras/tara)
VALID_ADDR_TYPES = {
    "PointAddress",
    "StreetAddress",
    "StreetName",
    "StreetInt",
    "Subaddress",
    "POI",
}


@dataclass
class GeocodedLocation:
    longitude: float
    latitude: float
    matched_address: str
    sector: int | None


def _extract_sector(text: str) -> int | None:
    match = re.search(r"Sector(?:ul)?\s*([1-6])", text, re.IGNORECASE)
    return int(match.group(1)) if match else None


async def geocode_bucharest_address(address_text: str) -> GeocodedLocation:
    query = address_text.strip()

    if settings.ARCGIS_API_KEY:
        url = "https://geocode-api.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates"
    else:
        url = "https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates"

    params = {
        "SingleLine": query,
        "f": "json",
        "countryCode": "ROU",
        "location": BUCHAREST_CENTER_BIAS,
        "outFields": "Match_addr,District,City,Addr_type",
        "maxLocations": 1,
    }
    if settings.ARCGIS_API_KEY:
        params["token"] = settings.ARCGIS_API_KEY

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Eroare la comunicarea cu serviciul ArcGIS Geocoding: {exc}",
        )

    if "error" in data:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"ArcGIS a returnat o eroare: {data['error'].get('message', 'necunoscuta')}",
        )

    candidates = data.get("candidates", [])
    if not candidates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adresa nu a putut fi gasita. Incearca sa incluzi strada si numarul (ex: Strada Academiei 14).",
        )

    best = candidates[0]
    attrs = best.get("attributes", {})
    addr_type = attrs.get("Addr_type", "")

    if best.get("score", 0) < 75 or addr_type not in VALID_ADDR_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adresa este prea vaga sau nu exista la nivel de strada. Specifica strada si numarul exact.",
        )

    location = best["location"]
    lon = float(location["x"])
    lat = float(location["y"])

    if not (BUCHAREST_LAT_MIN <= lat <= BUCHAREST_LAT_MAX and BUCHAREST_LON_MIN <= lon <= BUCHAREST_LON_MAX):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adresa gasita se afla in afara Municipiului Bucuresti.",
        )

    matched_addr = attrs.get("Match_addr") or query
    sector = _extract_sector(f"{attrs.get('District', '')} {matched_addr} {address_text}")

    return GeocodedLocation(
        longitude=lon,
        latitude=lat,
        matched_address=matched_addr,
        sector=sector,
    )
