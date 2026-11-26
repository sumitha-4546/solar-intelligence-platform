"""Comprehensive unit tests for the Solar Suitability Scoring Engine."""

from decimal import Decimal
import pytest

from services.scoring import (
    DEFAULT_WEIGHTS,
    ScoringValidationError,
    SuitabilityScorer,
    calculate_area_score,
    calculate_grid_score,
    calculate_infrastructure_score,
    calculate_slope_score,
    calculate_solar_score,
    classify_suitability,
    normalize_and_validate_weights,
)


class TestIndividualScoringFormulas:
    def test_solar_irradiance_thresholds_and_interpolation(self):
        assert calculate_solar_score(6.2) == 100.0
        assert calculate_solar_score(5.5) == 100.0
        assert calculate_solar_score(4.5) == pytest.approx(60.0)
        assert calculate_solar_score(3.0) == pytest.approx(0.0)
        assert calculate_solar_score(2.8) == 0.0
        assert calculate_solar_score(0.0) == 0.0

    def test_area_thresholds_and_interpolation(self):
        assert calculate_area_score(95000) == 100.0
        assert calculate_area_score(50000) == 100.0
        assert calculate_area_score(25000) == pytest.approx(44.444444, rel=1e-4)
        assert calculate_area_score(5000) == pytest.approx(0.0)
        assert calculate_area_score(4500) == 0.0

    def test_grid_distance_thresholds_and_inverse_linear(self):
        assert calculate_grid_score(0.5) == 100.0
        assert calculate_grid_score(1.0) == 100.0
        assert calculate_grid_score(8.0) == pytest.approx(63.157894, rel=1e-4)
        assert calculate_grid_score(20.0) == 0.0
        assert calculate_grid_score(25.0) == 0.0

    def test_slope_piecewise_thresholds(self):
        assert calculate_slope_score(0.0) == 100.0
        assert calculate_slope_score(2.5) == 100.0
        assert calculate_slope_score(5.0) == 100.0
        assert calculate_slope_score(8.0) == pytest.approx(85.0)
        assert calculate_slope_score(15.0) == pytest.approx(50.0)
        assert calculate_slope_score(18.0) == pytest.approx(20.0)
        assert calculate_slope_score(20.0) == pytest.approx(0.0)
        assert calculate_slope_score(20.1) == 0.0
        assert calculate_slope_score(25.0) == 0.0

    def test_infrastructure_proximity_thresholds(self):
        assert calculate_infrastructure_score(0.2) == 100.0
        assert calculate_infrastructure_score(0.5) == 100.0
        assert calculate_infrastructure_score(1.5) == pytest.approx(77.777777, rel=1e-4)
        assert calculate_infrastructure_score(5.0) == 0.0
        assert calculate_infrastructure_score(6.0) == 0.0

    @pytest.mark.parametrize("bad_val", [None, "abc", True, float("nan"), float("inf"), -1.0])
    def test_invalid_metric_inputs_raise_validation_error(self, bad_val):
        with pytest.raises(ScoringValidationError):
            calculate_solar_score(bad_val)
        with pytest.raises(ScoringValidationError):
            calculate_area_score(bad_val)
        with pytest.raises(ScoringValidationError):
            calculate_grid_score(bad_val)
        with pytest.raises(ScoringValidationError):
            calculate_slope_score(bad_val)
        with pytest.raises(ScoringValidationError):
            calculate_infrastructure_score(bad_val)

    def test_slope_above_90_rejected(self):
        with pytest.raises(ScoringValidationError):
            calculate_slope_score(95.0)


class TestWeightedScoringAndValidation:
    def test_sulur_airbase_exact_formula_result(self):
        scorer = SuitabilityScorer()
        breakdown = scorer.score_site(
            {
                "solar_irradiance_kwh": 6.2,
                "area_sqm": 95000,
                "grid_distance_km": 0.5,
                "slope_degrees": 0.8,
                "road_distance_km": 0.2,
            }
        )
        assert breakdown.solar_irradiance_score == Decimal("100.00")
        assert breakdown.area_score == Decimal("100.00")
        assert breakdown.grid_distance_score == Decimal("100.00")
        assert breakdown.slope_score == Decimal("100.00")
        assert breakdown.infrastructure_score == Decimal("100.00")
        assert breakdown.total_suitability_score == Decimal("100.00")
        assert breakdown.category == "Excellent"

    def test_valparai_valley_site_calculation(self):
        # Site 6 from CSV: irr=4.2, area=15000, grid=12.5, slope=15.8, road=4.2
        scorer = SuitabilityScorer(DEFAULT_WEIGHTS)
        breakdown = scorer.score_site(
            {
                "solar_irradiance_kwh": 4.2,
                "area_sqm": 15000,
                "grid_distance_km": 12.5,
                "slope_degrees": 15.8,
                "road_distance_km": 4.2,
            }
        )
        expected_solar = ((4.2 - 3.0) / 2.5) * 100  # 48.0
        expected_area = ((15000 - 5000) / 45000) * 100  # 22.2222...
        expected_grid = 100 - ((12.5 - 1.0) / 19.0) * 100  # 39.4736...
        expected_slope = 50 - ((15.8 - 15.0) / 5.0) * 50  # 42.0
        expected_infra = 100 - ((4.2 - 0.5) / 4.5) * 100  # 17.7777...
        expected_total = (
            expected_solar * 0.35
            + expected_area * 0.25
            + expected_grid * 0.20
            + expected_slope * 0.15
            + expected_infra * 0.05
        )
        assert float(breakdown.total_suitability_score) == pytest.approx(round(expected_total, 2), abs=0.01)

    def test_custom_weights_validation_rejects_bad_inputs(self):
        with pytest.raises(ScoringValidationError, match="sum to 1.0"):
            normalize_and_validate_weights(
                {"solar": 0.5, "area": 0.2, "grid": 0.2, "slope": 0.2, "infrastructure": 0.1}
            )
        with pytest.raises(ScoringValidationError):
            normalize_and_validate_weights(
                {"solar": -0.1, "area": 0.4, "grid": 0.3, "slope": 0.2, "infrastructure": 0.2}
            )
        with pytest.raises(ScoringValidationError, match="Missing"):
            normalize_and_validate_weights({"solar": 1.0})
        with pytest.raises(ScoringValidationError, match="Unknown"):
            normalize_and_validate_weights(
                {"solar": 0.35, "area": 0.25, "grid": 0.2, "slope": 0.15, "infrastructure": 0.05, "extra": 0.0}
            )

    def test_custom_weights_accepts_valid_sum_within_tolerance(self):
        weights = normalize_and_validate_weights(
            {"solar": 0.50, "area": 0.20, "grid": 0.15, "slope": 0.10, "infrastructure": 0.05}
        )
        assert sum(weights.values()) == pytest.approx(1.0)

    def test_suitability_categories(self):
        assert classify_suitability(92.0)["category"] == "Excellent"
        assert classify_suitability(80.0)["category"] == "Excellent"
        assert classify_suitability(79.99)["category"] == "Good"
        assert classify_suitability(60.0)["category"] == "Good"
        assert classify_suitability(59.99)["category"] == "Moderate"
        assert classify_suitability(40.0)["category"] == "Moderate"
        assert classify_suitability(39.99)["category"] == "Poor"
        assert classify_suitability(20.0)["category"] == "Poor"
        assert classify_suitability(19.99)["category"] == "Very Poor"
        assert classify_suitability(0.0)["category"] == "Very Poor"
