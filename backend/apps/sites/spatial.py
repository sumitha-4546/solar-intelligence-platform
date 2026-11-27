"""
Spatial Query Service for MySQL 8+ with Haversine Fallback.

Uses MySQL's native spherical distance function (`ST_Distance_Sphere`)
when connected to MySQL 8+, and falls back cleanly to indexed bounding-box
filtering plus Haversine great-circle calculations otherwise.
"""

from __future__ import annotations

import math
from typing import Iterable

from django.db import connection

EARTH_RADIUS_KM = 6371.0088


def is_mysql_spatial_available() -> bool:
    """Return True when running on MySQL 8+ with ST_Distance_Sphere support."""
    if connection.vendor != "mysql":
        return False
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT ST_Distance_Sphere(POINT(77.0, 11.0), POINT(77.1, 11.1));")
            return cursor.fetchone() is not None
    except Exception:
        return False


def get_spatial_capabilities() -> dict[str, object]:
    """Report active database backend and spatial mode for diagnostics and UI."""
    mysql_spatial = is_mysql_spatial_available()
    vendor = connection.vendor
    return {
        "database_vendor": vendor,
        "mysql_spatial_enabled": mysql_spatial,
        "spatial_mode": (
            "mysql_spatial_st_distance_sphere"
            if mysql_spatial
            else "haversine_bbox_fallback"
        ),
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

    Uses MySQL ST_Distance_Sphere with bounding-box pre-filter when available,
    or in-memory bounding-box + Haversine fallback.
    """
    lat_delta = radius_km / 111.32
    cos_lat = max(0.01, abs(math.cos(math.radians(center_lat))))
    lon_delta = radius_km / (111.32 * cos_lat)

    if is_mysql_spatial_available():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    site_id,
                    ST_Distance_Sphere(
                        POINT(CAST(longitude AS DOUBLE), CAST(latitude AS DOUBLE)),
                        POINT(%s, %s)
                    ) / 1000.0 AS distance_km
                FROM sites
                WHERE latitude BETWEEN %s AND %s
                  AND longitude BETWEEN %s AND %s
                HAVING distance_km <= %s
                ORDER BY distance_km ASC;
                """,
                [
                    center_lon,
                    center_lat,
                    center_lat - lat_delta,
                    center_lat + lat_delta,
                    center_lon - lon_delta,
                    center_lon + lon_delta,
                    radius_km,
                ],
            )
            distances = {row[0]: round(float(row[1]), 2) for row in cursor.fetchall()}

        matched = [
            (site, distances[site.site_id])
            for site in sites
            if site.site_id in distances and site.site_id != exclude_site_id
        ]
        matched.sort(key=lambda item: item[1])
        return matched[:limit] if limit else matched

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
