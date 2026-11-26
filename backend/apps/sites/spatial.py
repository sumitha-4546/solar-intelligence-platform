"""
Spatial Query Service with PostGIS / Standard PostgreSQL Fallback.

Uses PostGIS ST_DWithin and ST_Distance when the PostGIS extension is active
in PostgreSQL, and seamlessly falls back to indexed bounding-box filtering plus
Haversine geodesic distance calculation on standard PostgreSQL.
"""

from __future__ import annotations

import math
from typing import Iterable

from django.conf import settings
from django.db import connection

EARTH_RADIUS_KM = 6371.0088


def is_postgis_available() -> bool:
    """Return True if USE_POSTGIS is enabled and PostGIS extension is installed."""
    if not getattr(settings, "USE_POSTGIS", False):
        return False
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_extension WHERE extname = 'postgis';")
            return cursor.fetchone() is not None
    except Exception:
        return False


def get_spatial_capabilities() -> dict[str, object]:
    """Report active database backend and spatial mode for diagnostics and UI."""
    postgis_active = is_postgis_available()
    vendor = connection.vendor
    return {
        "database_vendor": vendor,
        "postgis_enabled": postgis_active,
        "spatial_mode": "postgis_geography" if postgis_active else "postgresql_haversine_fallback",
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def find_nearby_sites(
    sites: Iterable,
    center_lat: float,
    center_lon: float,
    radius_km: float,
    exclude_site_id: int | None = None,
    limit: int | None = None,
) -> list[tuple[object, float]]:
    """
    Filter and sort sites within `radius_km` of `(center_lat, center_lon)`.

    Uses PostGIS ST_DWithin/ST_Distance when available, or bounding-box + Haversine
    when running on standard PostgreSQL.
    """
    if is_postgis_available():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    site_id,
                    ST_Distance(
                        ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                    ) / 1000.0 AS distance_km
                FROM sites
                WHERE ST_DWithin(
                    ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    %s
                )
                ORDER BY distance_km ASC;
                """,
                [center_lon, center_lat, center_lon, center_lat, radius_km * 1000.0],
            )
            distances = {row[0]: round(float(row[1]), 2) for row in cursor.fetchall()}

        matched = [
            (site, distances[site.site_id])
            for site in sites
            if site.site_id in distances and site.site_id != exclude_site_id
        ]
        matched.sort(key=lambda item: item[1])
        return matched[:limit] if limit else matched

    # Standard PostgreSQL fallback: bounding-box pre-filter + Haversine
    lat_delta = radius_km / 111.32
    cos_lat = max(0.01, abs(math.cos(math.radians(center_lat))))
    lon_delta = radius_km / (111.32 * cos_lat)

    results: list[tuple[object, float]] = []
    for site in sites:
        if exclude_site_id is not None and site.site_id == exclude_site_id:
            continue
        slat = float(site.latitude)
        slon = float(site.longitude)
        if abs(slat - center_lat) > lat_delta or abs(slon - center_lon) > lon_delta:
            continue
        dist = haversine_km(center_lat, center_lon, slat, slon)
        if dist <= radius_km:
            results.append((site, round(dist, 2)))

    results.sort(key=lambda item: item[1])
    return results[:limit] if limit else results
