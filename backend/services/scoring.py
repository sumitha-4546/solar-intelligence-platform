"""
Reusable Solar Suitability Scoring Engine.

Implements the exact mathematical formulas and weighting rules defined in
Scoring_Calculation_Reference.md and database_schema.sql.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping


DEFAULT_WEIGHTS: dict[str, float] = {
    "solar": 0.35,
    "area": 0.25,
    "grid": 0.20,
    "slope": 0.15,
    "infrastructure": 0.05,
}

WEIGHT_PARAMETER_MAP: dict[str, str] = {
    "solar": "solar_irradiance_weight",
    "area": "area_weight",
    "grid": "grid_distance_weight",
    "slope": "slope_weight",
    "infrastructure": "infrastructure_weight",
}

PARAMETER_TO_CANONICAL: dict[str, str] = {v: k for k, v in WEIGHT_PARAMETER_MAP.items()}
PARAMETER_TO_CANONICAL["infra_weight"] = "infrastructure"

WEIGHT_SUM_TOLERANCE = 1e-4
TWO_DECIMALS = Decimal("0.01")
FIVE_DECIMALS = Decimal("0.00001")

SUITABILITY_CATEGORIES: tuple[dict[str, Any], ...] = (
    {
        "category": "Excellent",
        "min_score": 80.0,
        "color": "green",
        "hex": "#10b981",
        "recommendation": "Prioritize for immediate solar development and grid interconnection study.",
    },
    {
        "category": "Good",
        "min_score": 60.0,
        "color": "blue",
        "hex": "#3b82f6",
        "recommendation": "Viable candidate under standard engineering and permitting conditions.",
    },
    {
        "category": "Moderate",
        "min_score": 40.0,
        "color": "yellow",
        "hex": "#eab308",
        "recommendation": "Viable with targeted mitigation for limiting site constraints.",
    },
    {
        "category": "Poor",
        "min_score": 20.0,
        "color": "orange",
        "hex": "#f97316",
        "recommendation": "High development friction; detailed feasibility and cost-benefit study needed.",
    },
    {
        "category": "Very Poor",
        "min_score": 0.0,
        "color": "red",
        "hex": "#ef4444",
        "recommendation": "Not recommended for utility-scale solar deployment under current criteria.",
    },
)


class ScoringValidationError(ValueError):
    """Raised when input metrics or scoring weights fail validation."""


def _validate_numeric(value: Any, field_name: str, *, min_value: float = 0.0, max_value: float | None = None) -> float:
    """Validate that an input value is a finite real number within bounds."""
    if value is None or isinstance(value, bool):
        raise ScoringValidationError(f"{field_name} is required and must be numeric.")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ScoringValidationError(f"{field_name} must be a valid number, got {value!r}.") from exc

    if not math.isfinite(numeric):
        raise ScoringValidationError(f"{field_name} must be finite, got {value!r}.")
    if numeric < min_value:
        raise ScoringValidationError(f"{field_name} must be >= {min_value}, got {numeric}.")
    if max_value is not None and numeric > max_value:
        raise ScoringValidationError(f"{field_name} must be <= {max_value}, got {numeric}.")
    return numeric


def clamp_score(score: float) -> float:
    """Clamp a raw score strictly into [0.0, 100.0]."""
    return max(0.0, min(100.0, float(score)))


def to_decimal_score(score: float) -> Decimal:
    """Clamp and round a score to 2 decimal places using ROUND_HALF_UP."""
    clamped = clamp_score(score)
    return Decimal(str(clamped)).quantize(TWO_DECIMALS, rounding=ROUND_HALF_UP)


def calculate_solar_score(solar_irradiance_kwh: Any) -> float:
    """
    Calculate normalized solar irradiance score (0-100).

    Formula:
      - >= 5.5 kWh/m2/day -> 100
      - < 3.0 kWh/m2/day  -> 0
      - Otherwise         -> ((irradiance - 3.0) / 2.5) * 100
    """
    irr = _validate_numeric(solar_irradiance_kwh, "solar_irradiance_kwh", min_value=0.0)
    if irr >= 5.5:
        return 100.0
    if irr < 3.0:
        return 0.0
    return clamp_score(((irr - 3.0) / 2.5) * 100.0)


def calculate_area_score(area_sqm: Any) -> float:
    """
    Calculate normalized available land area score (0-100).

    Formula:
      - >= 50,000 sqm -> 100
      - < 5,000 sqm   -> 0
      - Otherwise     -> ((area - 5000) / 45000) * 100
    """
    area = _validate_numeric(area_sqm, "area_sqm", min_value=0.0)
    if area >= 50000.0:
        return 100.0
    if area < 5000.0:
        return 0.0
    return clamp_score(((area - 5000.0) / 45000.0) * 100.0)


def calculate_grid_score(grid_distance_km: Any) -> float:
    """
    Calculate normalized power grid proximity score (0-100).

    Formula:
      - <= 1 km  -> 100
      - >= 20 km -> 0
      - Otherwise -> 100 - ((distance - 1) / 19) * 100
    """
    distance = _validate_numeric(grid_distance_km, "grid_distance_km", min_value=0.0)
    if distance <= 1.0:
        return 100.0
    if distance >= 20.0:
        return 0.0
    return clamp_score(100.0 - ((distance - 1.0) / 19.0) * 100.0)


def calculate_slope_score(slope_degrees: Any) -> float:
    """
    Calculate normalized terrain slope score (0-100).

    Formula:
      - <= 5 deg     -> 100
      - > 20 deg     -> 0
      - 5-15 deg     -> 100 - ((slope - 5) / 10) * 50
      - 15-20 deg    -> 50 - ((slope - 15) / 5) * 50
    """
    slope = _validate_numeric(slope_degrees, "slope_degrees", min_value=0.0, max_value=90.0)
    if slope <= 5.0:
        return 100.0
    if slope > 20.0:
        return 0.0
    if slope <= 15.0:
        return clamp_score(100.0 - ((slope - 5.0) / 10.0) * 50.0)
    return clamp_score(50.0 - ((slope - 15.0) / 5.0) * 50.0)


def calculate_infrastructure_score(road_distance_km: Any) -> float:
    """
    Calculate normalized road/infrastructure proximity score (0-100).

    Formula:
      - <= 0.5 km -> 100
      - >= 5.0 km -> 0
      - Otherwise -> 100 - ((road_distance - 0.5) / 4.5) * 100
    """
    distance = _validate_numeric(road_distance_km, "road_distance_km", min_value=0.0)
    if distance <= 0.5:
        return 100.0
    if distance >= 5.0:
        return 0.0
    return clamp_score(100.0 - ((distance - 0.5) / 4.5) * 100.0)


def classify_suitability(score: float | Decimal) -> dict[str, str]:
    """Return suitability category label, color token, and recommendation."""
    val = float(score)
    for tier in SUITABILITY_CATEGORIES:
        if val >= tier["min_score"]:
            return {
                "category": tier["category"],
                "color": tier["color"],
                "hex": tier["hex"],
                "recommendation": tier["recommendation"],
            }
    last = SUITABILITY_CATEGORIES[-1]
    return {
        "category": last["category"],
        "color": last["color"],
        "hex": last["hex"],
        "recommendation": last["recommendation"],
    }


def normalize_and_validate_weights(weights: Mapping[str, Any] | None) -> dict[str, float]:
    """
    Validate custom scoring weights.

    Accepts canonical keys (`solar`, `area`, `grid`, `slope`, `infrastructure`)
    or DB parameter names (`solar_irradiance_weight`, etc.).
    Ensures every weight is finite, within [0, 1], and the five weights sum to 1.0
    within WEIGHT_SUM_TOLERANCE.
    """
    if weights is None:
        return dict(DEFAULT_WEIGHTS)

    if not isinstance(weights, Mapping):
        raise ScoringValidationError("Weights must be provided as an object mapping parameter names to numbers.")

    normalized: dict[str, float] = {}
    unknown_keys: list[str] = []

    for raw_key, raw_val in weights.items():
        canonical = raw_key if raw_key in DEFAULT_WEIGHTS else PARAMETER_TO_CANONICAL.get(raw_key)
        if canonical is None:
            unknown_keys.append(str(raw_key))
            continue
        if canonical in normalized:
            raise ScoringValidationError(f"Duplicate weight key provided for '{canonical}'.")
        normalized[canonical] = _validate_numeric(raw_val, f"weight.{canonical}", min_value=0.0, max_value=1.0)

    if unknown_keys:
        raise ScoringValidationError(
            f"Unknown weight parameter(s): {', '.join(sorted(unknown_keys))}. "
            f"Expected keys: {', '.join(DEFAULT_WEIGHTS.keys())}."
        )

    missing = [key for key in DEFAULT_WEIGHTS if key not in normalized]
    if missing:
        raise ScoringValidationError(
            f"Missing required weight parameter(s): {', '.join(missing)}."
        )

    total = sum(normalized.values())
    if abs(total - 1.0) > WEIGHT_SUM_TOLERANCE:
        raise ScoringValidationError(
            f"Weights must sum to 1.0 (100%), got {total:.4f} ({total * 100:.2f}%)."
        )

    return normalized


@dataclass(frozen=True)
class ScoringBreakdown:
    """Persisted-precision suitability breakdown for a single site."""

    solar_irradiance_score: Decimal
    area_score: Decimal
    grid_distance_score: Decimal
    slope_score: Decimal
    infrastructure_score: Decimal
    total_suitability_score: Decimal
    weights_used: dict[str, float]
    category: str
    category_color: str
    category_hex: str
    recommendation: str
    raw_scores: dict[str, float]
    weighted_contributions: dict[str, Decimal]

    def to_dict(self) -> dict[str, Any]:
        return {
            "solar_irradiance_score": float(self.solar_irradiance_score),
            "area_score": float(self.area_score),
            "grid_distance_score": float(self.grid_distance_score),
            "slope_score": float(self.slope_score),
            "infrastructure_score": float(self.infrastructure_score),
            "total_suitability_score": float(self.total_suitability_score),
            "category": self.category,
            "category_color": self.category_color,
            "category_hex": self.category_hex,
            "recommendation": self.recommendation,
            "weights_used": self.weights_used,
            "weighted_contributions": {k: float(v) for k, v in self.weighted_contributions.items()},
        }


class SuitabilityScorer:
    """Reusable scoring service for computing site suitability scores."""

    def __init__(self, weights: Mapping[str, Any] | None = None) -> None:
        self.weights = normalize_and_validate_weights(weights)

    def score_site(self, site_data: Mapping[str, Any]) -> ScoringBreakdown:
        """Compute individual component scores and weighted suitability score for a site."""
        required_fields = (
            "solar_irradiance_kwh",
            "area_sqm",
            "grid_distance_km",
            "slope_degrees",
            "road_distance_km",
        )
        for field in required_fields:
            if field not in site_data or site_data[field] is None:
                raise ScoringValidationError(f"Missing required site metric '{field}'.")

        raw_scores = {
            "solar": calculate_solar_score(site_data["solar_irradiance_kwh"]),
            "area": calculate_area_score(site_data["area_sqm"]),
            "grid": calculate_grid_score(site_data["grid_distance_km"]),
            "slope": calculate_slope_score(site_data["slope_degrees"]),
            "infrastructure": calculate_infrastructure_score(site_data["road_distance_km"]),
        }

        weighted_float = sum(raw_scores[k] * self.weights[k] for k in DEFAULT_WEIGHTS)
        total_decimal = to_decimal_score(weighted_float)
        classification = classify_suitability(total_decimal)

        contributions = {
            key: to_decimal_score(raw_scores[key] * self.weights[key])
            for key in DEFAULT_WEIGHTS
        }

        return ScoringBreakdown(
            solar_irradiance_score=to_decimal_score(raw_scores["solar"]),
            area_score=to_decimal_score(raw_scores["area"]),
            grid_distance_score=to_decimal_score(raw_scores["grid"]),
            slope_score=to_decimal_score(raw_scores["slope"]),
            infrastructure_score=to_decimal_score(raw_scores["infrastructure"]),
            total_suitability_score=total_decimal,
            weights_used=dict(self.weights),
            category=classification["category"],
            category_color=classification["color"],
            category_hex=classification["hex"],
            recommendation=classification["recommendation"],
            raw_scores=raw_scores,
            weighted_contributions=contributions,
        )
