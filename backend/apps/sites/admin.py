from django.contrib import admin
from apps.sites.models import Site


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ("site_id", "site_name", "region", "land_type", "area_sqm", "solar_irradiance_kwh")
    search_fields = ("site_name", "region", "land_type")
    list_filter = ("region", "land_type")
