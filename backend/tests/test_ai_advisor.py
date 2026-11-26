"""Tests for AI Solar Site Advisor (Google Gemini grounding, caching, and score immutability)."""

from decimal import Decimal
from unittest.mock import patch
import pytest
from rest_framework.test import APIClient

from apps.analysis.models import AiSiteAdvice
from apps.analysis.service import execute_analysis
from apps.sites.models import Site
from services.ai_advisor import AiAdvisorConfigurationError, AiAdvisorUpstreamError


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def site_with_run(db):
    site = Site.objects.create(
        site_id=9,
        site_name="Sulur Airbase Adjacent",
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
    )
    run_data = execute_analysis(name="Default Assessment Baseline", preview=False, is_default=True)
    return site, run_data["run_id"]


MOCK_ADVICE = {
    "natural_language_explanation": (
        "Sulur Airbase Adjacent achieves a deterministic score of 100.00 (Excellent, Rank #1 of 1) "
        "driven by 6.20 kWh/m2/day irradiance, 95,000 m2 flat open land, and 0.50 km grid proximity."
    ),
    "strengths": [
        "Solar irradiance of 6.20 kWh/m2/day exceeds the 5.50 threshold for a full 100.0 score.",
        "95,000 m2 parcel (~9.5 MW potential) with 0.80 degree slope minimizes civil grading.",
    ],
    "weaknesses_and_limitations": [
        "No major technical constraints identified in the supplied survey metrics; local geotechnical verification remains required.",
    ],
    "improvement_recommendations": [
        "Proceed to detailed PVsyst yield simulation and geotechnical soil testing.",
    ],
    "infrastructure_recommendations": [
        "Leverage the 0.50 km grid proximity and 0.20 km road access to minimize tie-line and spur-road CAPEX.",
    ],
    "investment_readiness": {
        "status": "High Readiness",
        "summary": "Tier-1 candidate suitable for immediate permitting and grid interconnection application.",
        "key_next_steps": [
            "Confirm substation bay availability at the 0.50 km tie-in point.",
            "Complete geotechnical and hydrological due diligence.",
        ],
    },
}


@pytest.mark.django_db
class TestAiSolarSiteAdvisor:
    def test_get_returns_uncached_empty_advice_initially(self, api_client, site_with_run):
        site, run_id = site_with_run
        resp = api_client.get(f"/api/sites/{site.site_id}/ai-advisor")
        assert resp.status_code == 200
        body = resp.json()
        assert body["cached"] is False
        assert body["scores_locked"] is True
        assert body["deterministic_score"] == 100.0
        assert body["run_id"] == run_id
        assert body["advice"] is None

    def test_post_generates_caches_and_preserves_deterministic_scores(self, api_client, site_with_run):
        site, run_id = site_with_run
        with patch(
            "apps.analytics.views.generate_gemini_site_advice",
            return_value=(MOCK_ADVICE, "gemini-2.5-flash"),
        ) as mock_gen:
            resp1 = api_client.post(f"/api/sites/{site.site_id}/ai-advisor", data={}, format="json")
            assert resp1.status_code == 201
            data1 = resp1.json()
            assert data1["cached"] is False
            assert data1["scores_locked"] is True
            assert data1["deterministic_score"] == 100.0
            assert data1["advice"]["investment_readiness"]["status"] == "High Readiness"
            assert mock_gen.call_count == 1
            assert AiSiteAdvice.objects.filter(site=site, run_id=run_id).count() == 1

            # Second POST without refresh returns cached DB advice without calling Gemini
            resp2 = api_client.post(f"/api/sites/{site.site_id}/ai-advisor", data={}, format="json")
            assert resp2.status_code == 200
            assert resp2.json()["cached"] is True
            assert mock_gen.call_count == 1

            # Refresh=true calls Gemini again and updates cache
            resp3 = api_client.post(
                f"/api/sites/{site.site_id}/ai-advisor",
                data={"refresh": True},
                format="json",
            )
            assert resp3.status_code == 201
            assert resp3.json()["cached"] is False
            assert mock_gen.call_count == 2

        # Verify site detail score remains strictly deterministic
        detail_resp = api_client.get(f"/api/sites/{site.site_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["analysis"]["total_suitability_score"] == 100.0

    def test_missing_api_key_and_upstream_errors_fail_honestly(self, api_client, site_with_run):
        site, _ = site_with_run
        with patch(
            "apps.analytics.views.generate_gemini_site_advice",
            side_effect=AiAdvisorConfigurationError("GEMINI_API_KEY is missing"),
        ):
            r1 = api_client.post(f"/api/sites/{site.site_id}/ai-advisor", data={}, format="json")
            assert r1.status_code == 503
            assert r1.json()["error"] == "ai_not_configured"

        with patch(
            "apps.analytics.views.generate_gemini_site_advice",
            side_effect=AiAdvisorUpstreamError("Quota exceeded"),
        ):
            r2 = api_client.post(f"/api/sites/{site.site_id}/ai-advisor", data={}, format="json")
            assert r2.status_code == 502
            assert r2.json()["error"] == "ai_upstream_error"
