"""Integration tests for all Solar Intelligence REST API endpoints."""

from decimal import Decimal
import json
import pytest
from rest_framework.test import APIClient

from apps.analysis.models import AnalysisRun
from apps.analysis.service import execute_analysis
from apps.sites.models import Site


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def seeded_sites(db):
    sites = [
        Site.objects.create(
            site_id=1,
            site_name="Alpha Prime Solar",
            latitude=Decimal("11.0244000"),
            longitude=Decimal("77.1686000"),
            area_sqm=95000,
            solar_irradiance_kwh=Decimal("6.20"),
            grid_distance_km=Decimal("0.50"),
            slope_degrees=Decimal("0.80"),
            road_distance_km=Decimal("0.20"),
            elevation_m=405,
            land_type="Open Land",
            region="Tamil Nadu",
        ),
        Site.objects.create(
            site_id=2,
            site_name="Beta Grid Industrial",
            latitude=Decimal("11.1936000"),
            longitude=Decimal("77.2686000"),
            area_sqm=30000,
            solar_irradiance_kwh=Decimal("5.00"),
            grid_distance_km=Decimal("0.80"),
            slope_degrees=Decimal("4.00"),
            road_distance_km=Decimal("0.40"),
            elevation_m=380,
            land_type="Industrial",
            region="Tamil Nadu",
        ),
        Site.objects.create(
            site_id=3,
            site_name="Gamma Steep Hills",
            latitude=Decimal("10.3269000"),
            longitude=Decimal("76.9511000"),
            area_sqm=15000,
            solar_irradiance_kwh=Decimal("4.20"),
            grid_distance_km=Decimal("12.50"),
            slope_degrees=Decimal("15.80"),
            road_distance_km=Decimal("4.20"),
            elevation_m=1180,
            land_type="Hilly",
            region="Kerala Border",
        ),
    ]
    execute_analysis(name="Default Assessment Baseline", preview=False, is_default=True)
    return sites


@pytest.mark.django_db
class TestSolarIntelligenceAPI:
    def test_health_endpoint(self, api_client, seeded_sites):
        resp = api_client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"
        assert resp.json()["total_sites"] == 3

    def test_sites_list_filtering_sorting_and_pagination(self, api_client, seeded_sites):
        resp = api_client.get("/api/sites", {"limit": 2, "offset": 0, "sort_by": "total_suitability_score", "order": "desc"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_count"] == 3
        assert data["count"] == 2
        assert data["results"][0]["site_name"] == "Alpha Prime Solar"
        assert data["results"][0]["total_suitability_score"] == 100.0

        # Filter by min_score
        filtered = api_client.get("/api/sites", {"min_score": 90})
        assert filtered.status_code == 200
        assert filtered.json()["total_count"] == 1

        # Filter by land_type
        hilly = api_client.get("/api/sites", {"land_type": "Hilly"})
        assert hilly.status_code == 200
        assert hilly.json()["total_count"] == 1
        assert hilly.json()["results"][0]["site_id"] == 3

    def test_sites_map_geojson_endpoint(self, api_client, seeded_sites):
        resp = api_client.get("/api/sites/map")
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 3
        assert body["geojson"]["type"] == "FeatureCollection"
        assert len(body["geojson"]["features"]) == 3

    def test_site_detail_explainability_and_404(self, api_client, seeded_sites):
        resp = api_client.get("/api/sites/1")
        assert resp.status_code == 200
        body = resp.json()
        assert body["site"]["site_name"] == "Alpha Prime Solar"
        assert body["analysis"]["total_suitability_score"] == 100.0
        assert len(body["explainability"]["components"]) == 5
        assert len(body["explainability"]["strengths"]) >= 1

        not_found = api_client.get("/api/sites/99999")
        assert not_found.status_code == 404

    def test_analyze_preview_and_persist_with_validation(self, api_client, seeded_sites):
        # Invalid weight sum -> 400
        bad = api_client.post(
            "/api/analyze",
            data={"weights": {"solar": 0.5, "area": 0.5, "grid": 0.2, "slope": 0.0, "infrastructure": 0.0}},
            format="json",
        )
        assert bad.status_code == 400
        assert bad.json()["error"] == "validation_error"

        # Preview -> does not persist AnalysisRun
        runs_before = AnalysisRun.objects.count()
        preview = api_client.post(
            "/api/analyze",
            data={
                "preview": True,
                "weights": {"solar": 0.2, "area": 0.2, "grid": 0.4, "slope": 0.1, "infrastructure": 0.1},
            },
            format="json",
        )
        assert preview.status_code == 200
        assert preview.json()["preview"] is True
        assert AnalysisRun.objects.count() == runs_before

        # Persist -> creates new AnalysisRun
        saved = api_client.post(
            "/api/analyze",
            data={
                "name": "Grid Priority Run",
                "preview": False,
                "weights": {"solar": 0.2, "area": 0.2, "grid": 0.4, "slope": 0.1, "infrastructure": 0.1},
            },
            format="json",
        )
        assert saved.status_code == 201
        assert AnalysisRun.objects.count() == runs_before + 1
        assert saved.json()["run_id"] is not None

        # History endpoints
        hist = api_client.get("/api/analysis/history")
        assert hist.status_code == 200
        assert hist.json()["count"] >= 2

    def test_statistics_endpoint(self, api_client, seeded_sites):
        resp = api_client.get("/api/statistics")
        assert resp.status_code == 200
        body = resp.json()
        assert body["kpis"]["total_sites"] == 3
        assert body["kpis"]["excellent_sites"] >= 1
        assert len(body["regional_distribution"]) == 2
        assert len(body["land_type_distribution"]) == 3

    def test_export_csv_and_json_with_filters(self, api_client, seeded_sites):
        csv_resp = api_client.get("/api/export", {"format": "csv", "min_score": 80})
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp["Content-Type"]
        lines = csv_resp.content.decode("utf-8").strip().splitlines()
        assert len(lines) >= 2  # header + at least 1 site

        json_resp = api_client.get("/api/export", {"format": "json", "region": "Kerala Border"})
        assert json_resp.status_code == 200
        payload = json.loads(json_resp.content.decode("utf-8"))
        assert payload["exported_count"] == 1
        assert payload["sites"][0]["site_name"] == "Gamma Steep Hills"

        bad_fmt = api_client.get("/api/export", {"format": "xml"})
        assert bad_fmt.status_code == 400

    def test_query_validation_rejects_nan_nonpositive_run_and_bad_top_limit(self, api_client, seeded_sites):
        assert api_client.get("/api/sites", {"min_score": "NaN"}).status_code == 400
        assert api_client.get("/api/sites", {"max_score": "inf"}).status_code == 400
        assert api_client.get("/api/sites", {"run_id": 0}).status_code == 400
        assert api_client.get("/api/sites/top-ranked", {"limit": 0}).status_code == 400
        assert api_client.get("/api/sites/top-ranked", {"limit": 101}).status_code == 400

    def test_five_decimal_weight_persistence_and_serializer_validation(self, api_client, seeded_sites):
        from apps.analysis.service import get_active_weights

        # 0.3333 + 0.3333 + 0.3334 = 1.0000 must persist without 3-decimal quantization fallback
        resp = api_client.post(
            "/api/analyze",
            data={
                "name": "Thirds Precision",
                "preview": "false",
                "weights": {"solar": 0.3333, "area": 0.3333, "grid": 0.3334, "slope": 0.0, "infrastructure": 0.0},
            },
            format="json",
        )
        assert resp.status_code == 201
        active = get_active_weights()
        assert active["solar"] == pytest.approx(0.3333, abs=1e-5)
        assert active["grid"] == pytest.approx(0.3334, abs=1e-5)

        # Oversized run name rejected with 400 instead of DB 500
        bad_name = api_client.post(
            "/api/analyze",
            data={
                "name": "x" * 200,
                "weights": {"solar": 0.35, "area": 0.25, "grid": 0.2, "slope": 0.15, "infrastructure": 0.05},
            },
            format="json",
        )
        assert bad_name.status_code == 400

    def test_csv_export_neutralizes_formula_injection(self, api_client, seeded_sites):
        Site.objects.create(
            site_id=99,
            site_name="=CMD|'/C calc'!A0",
            latitude=Decimal("11.0500000"),
            longitude=Decimal("77.0500000"),
            area_sqm=50000,
            solar_irradiance_kwh=Decimal("5.80"),
            grid_distance_km=Decimal("1.00"),
            slope_degrees=Decimal("2.00"),
            road_distance_km=Decimal("0.40"),
            elevation_m=300,
            land_type="Open Land",
            region="Tamil Nadu",
        )
        csv_resp = api_client.get("/api/export", {"format": "csv", "search": "CMD"})
        assert csv_resp.status_code == 200
        body = csv_resp.content.decode("utf-8")
        assert "'=CMD|'/C calc'!A0" in body
