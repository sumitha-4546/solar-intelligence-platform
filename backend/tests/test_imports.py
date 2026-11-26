"""Tests for CSV validation, duplicate detection, and idempotent importing."""

import io
import pytest

from apps.imports.services import CSVImportError, import_sites_from_csv
from apps.sites.models import Site


@pytest.mark.django_db
class TestCSVImportService:
    def test_valid_csv_import_and_idempotent_duplicate_skipping(self):
        csv_content = (
            "site_id,site_name,latitude,longitude,area_sqm,solar_irradiance_kwh,"
            "grid_distance_km,slope_degrees,road_distance_km,elevation_m,land_type,region\n"
            "101,Test Alpha Site,11.1000,77.1000,55000,5.9,1.2,2.0,0.4,350,Open Land,Tamil Nadu\n"
            "102,Test Beta Site,11.2000,77.2000,25000,4.8,6.5,8.0,1.5,410,Industrial,Tamil Nadu\n"
        )
        report1 = import_sites_from_csv(io.StringIO(csv_content))
        assert report1.total_rows == 2
        assert report1.imported_count == 2
        assert report1.duplicate_count == 0
        assert report1.rejected_count == 0
        assert Site.objects.count() == 2

        # Re-importing same CSV should skip duplicates
        report2 = import_sites_from_csv(io.StringIO(csv_content))
        assert report2.imported_count == 0
        assert report2.duplicate_count == 2
        assert Site.objects.count() == 2

    def test_invalid_coordinates_and_missing_values_rejected(self):
        csv_content = (
            "site_id,site_name,latitude,longitude,area_sqm,solar_irradiance_kwh,"
            "grid_distance_km,slope_degrees,road_distance_km,elevation_m,land_type,region\n"
            "201,Bad Latitude,95.0000,77.1000,55000,5.9,1.2,2.0,0.4,350,Open Land,Tamil Nadu\n"
            "202,Missing Area,11.2000,77.2000,,4.8,6.5,8.0,1.5,410,Industrial,Tamil Nadu\n"
            "203,Valid Gamma,11.3000,77.3000,40000,5.6,2.2,3.0,0.6,310,Agricultural,Tamil Nadu\n"
        )
        report = import_sites_from_csv(io.StringIO(csv_content))
        assert report.total_rows == 3
        assert report.imported_count == 1
        assert report.rejected_count == 2
        assert len(report.errors) == 2
        assert Site.objects.filter(site_name="Valid Gamma").exists()

    def test_missing_required_columns_raises_error(self):
        bad_csv = "site_name,latitude\nOnlyName,11.0\n"
        with pytest.raises(CSVImportError, match="Missing required CSV column"):
            import_sites_from_csv(io.StringIO(bad_csv))

    def test_extreme_numeric_overflow_values_rejected_cleanly(self):
        csv_content = (
            "site_id,site_name,latitude,longitude,area_sqm,solar_irradiance_kwh,"
            "grid_distance_km,slope_degrees,road_distance_km,elevation_m,land_type,region\n"
            "301,Overflow Area,11.1,77.1,999999999999,5.5,1.0,2.0,0.5,350,Open Land,Tamil Nadu\n"
            "302,Overflow Irrad,11.2,77.2,50000,150.0,1.0,2.0,0.5,350,Open Land,Tamil Nadu\n"
            "303,Invalid Elev,11.3,77.3,50000,5.5,1.0,2.0,0.5,25000,Open Land,Tamil Nadu\n"
        )
        report = import_sites_from_csv(io.StringIO(csv_content))
        assert report.imported_count == 0
        assert report.rejected_count == 3
        assert len(report.errors) == 3
