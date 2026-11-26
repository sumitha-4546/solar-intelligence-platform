"""Django ORM models for Solar Sites."""

from __future__ import annotations

from django.db import models
from django.db.models import Q


class Site(models.Model):
    """Represents a potential solar installation site with spatial & environmental metrics."""

    site_id = models.AutoField(primary_key=True)
    site_name = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    area_sqm = models.IntegerField()
    solar_irradiance_kwh = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        help_text="Average daily solar irradiance in kWh/m²/day",
    )
    grid_distance_km = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Distance to nearest power grid in kilometers",
    )
    slope_degrees = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        help_text="Terrain slope in degrees",
    )
    road_distance_km = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Distance to nearest road in kilometers",
    )
    elevation_m = models.IntegerField(help_text="Elevation above sea level in meters")
    land_type = models.CharField(max_length=50)
    region = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sites"
        ordering = ["site_id"]
        indexes = [
            models.Index(fields=["latitude"], name="idx_sites_latitude"),
            models.Index(fields=["longitude"], name="idx_sites_longitude"),
            models.Index(fields=["latitude", "longitude"], name="idx_sites_coords"),
            models.Index(fields=["region"], name="idx_sites_region"),
            models.Index(fields=["land_type"], name="idx_sites_land_type"),
            models.Index(fields=["site_name"], name="idx_sites_name"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90),
                name="chk_sites_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180),
                name="chk_sites_longitude_range",
            ),
            models.CheckConstraint(
                condition=Q(area_sqm__gte=0),
                name="chk_sites_area_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(solar_irradiance_kwh__gte=0),
                name="chk_sites_irradiance_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(grid_distance_km__gte=0),
                name="chk_sites_grid_dist_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(slope_degrees__gte=0, slope_degrees__lte=90),
                name="chk_sites_slope_range",
            ),
            models.CheckConstraint(
                condition=Q(road_distance_km__gte=0),
                name="chk_sites_road_dist_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.site_name} (#{self.site_id})"

    def to_metric_dict(self) -> dict[str, float | int]:
        return {
            "solar_irradiance_kwh": float(self.solar_irradiance_kwh),
            "area_sqm": int(self.area_sqm),
            "grid_distance_km": float(self.grid_distance_km),
            "slope_degrees": float(self.slope_degrees),
            "road_distance_km": float(self.road_distance_km),
            "elevation_m": int(self.elevation_m),
            "land_type": self.land_type,
        }
