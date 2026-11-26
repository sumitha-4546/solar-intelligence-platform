"""
Deterministic Rule-Based Explainable Analysis Service.

Generates transparent, threshold-grounded technical explanations, strengths,
limitations, and improvement opportunities for each solar site without using LLMs.
"""

from __future__ import annotations

from typing import Any, Mapping

from services.scoring import ScoringBreakdown


def estimate_capacity_mw(area_sqm: float | int) -> float:
    """
    Estimate solar PV capacity in MW using the reference conversion:
    ~10,000 m² per 1 MW (100 W/m² effective density at 50% GCR).
    """
    return round(float(area_sqm) / 10000.0, 2)


def _explain_solar(irr: float, score: float) -> tuple[str, str]:
    if irr >= 5.5:
        return (
            "Optimal",
            f"Strong solar potential: the site receives {irr:.2f} kWh/m²/day, exceeding the 5.5 kWh/m²/day optimal threshold.",
        )
    if irr >= 4.5:
        return (
            "Good",
            f"Solid solar resource: {irr:.2f} kWh/m²/day falls in the 4.5–5.5 kWh/m²/day viable commercial band.",
        )
    if irr >= 3.0:
        return (
            "Moderate",
            f"Moderate solar irradiance of {irr:.2f} kWh/m²/day is above the 3.0 kWh/m²/day minimum but below the 5.5 optimal ceiling.",
        )
    return (
        "Unsuitable",
        f"Insufficient solar resource: {irr:.2f} kWh/m²/day is below the 3.0 kWh/m²/day minimum viability threshold.",
    )


def _explain_area(area: int, score: float) -> tuple[str, str]:
    mw = estimate_capacity_mw(area)
    if area >= 50000:
        return (
            "Optimal",
            f"Utility-scale parcel: {area:,} m² (~{mw:.2f} MW potential) meets or exceeds the 50,000 m² full-score threshold.",
        )
    if area >= 25000:
        return (
            "Good",
            f"Commercial-scale parcel: {area:,} m² (~{mw:.2f} MW potential) supports mid-sized array deployment.",
        )
    if area >= 5000:
        return (
            "Constrained",
            f"Limited parcel size: {area:,} m² (~{mw:.2f} MW potential) is above the 5,000 m² floor but constrains economies of scale.",
        )
    return (
        "Unsuitable",
        f"Undersized parcel: {area:,} m² falls below the 5,000 m² minimum viable threshold.",
    )


def _explain_grid(dist: float, score: float) -> tuple[str, str]:
    if dist <= 1.0:
        return (
            "Optimal",
            f"Direct grid proximity: nearest substation/line is {dist:.2f} km away (within the ≤ 1.0 km optimal threshold), minimizing interconnection CAPEX.",
        )
    if dist <= 5.0:
        return (
            "Good",
            f"Manageable grid interconnection: {dist:.2f} km to the nearest power grid implies moderate tie-line cost.",
        )
    if dist < 20.0:
        return (
            "Constrained",
            f"Extended grid tie-in: {dist:.2f} km grid distance increases transmission losses and line construction cost.",
        )
    return (
        "Unsuitable",
        f"Prohibitive grid distance: {dist:.2f} km meets or exceeds the 20.0 km cutoff.",
    )


def _explain_slope(slope: float, score: float) -> tuple[str, str]:
    if slope <= 5.0:
        return (
            "Optimal",
            f"Flat/nearly flat terrain: {slope:.2f}° slope is within the ≤ 5.0° threshold, avoiding heavy earthwork and racking customization.",
        )
    if slope <= 15.0:
        return (
            "Moderate",
            f"Gentle-to-moderate slope: {slope:.2f}° falls in the 5°–15° tier, requiring moderate grading and tracker tilt adjustment.",
        )
    if slope <= 20.0:
        return (
            "Constrained",
            f"Steep terrain: {slope:.2f}° lies in the 15°–20° upper penalty tier, significantly raising civil engineering costs.",
        )
    return (
        "Unsuitable",
        f"Excessive slope: {slope:.2f}° exceeds the 20.0° maximum engineering limit.",
    )


def _explain_infrastructure(road_dist: float, score: float) -> tuple[str, str]:
    if road_dist <= 0.5:
        return (
            "Optimal",
            f"Direct road access: {road_dist:.2f} km from the nearest road (≤ 0.5 km threshold) supports heavy module delivery and O&M.",
        )
    if road_dist <= 2.0:
        return (
            "Good",
            f"Accessible site: {road_dist:.2f} km road distance requires only short spur-road construction.",
        )
    if road_dist < 5.0:
        return (
            "Constrained",
            f"Remote access: {road_dist:.2f} km to the nearest road increases civil road-building requirements.",
        )
    return (
        "Unsuitable",
        f"No practical road access: {road_dist:.2f} km meets or exceeds the 5.0 km cutoff.",
    )


def generate_site_explanation(site_data: Mapping[str, Any], breakdown: ScoringBreakdown) -> dict[str, Any]:
    """Build full structured parameter explanations, strengths, limitations, and opportunities."""
    irr = float(site_data["solar_irradiance_kwh"])
    area = int(site_data["area_sqm"])
    grid_dist = float(site_data["grid_distance_km"])
    slope = float(site_data["slope_degrees"])
    road_dist = float(site_data["road_distance_km"])
    elevation = int(site_data["elevation_m"])
    land_type = str(site_data["land_type"])

    solar_rating, solar_text = _explain_solar(irr, float(breakdown.solar_irradiance_score))
    area_rating, area_text = _explain_area(area, float(breakdown.area_score))
    grid_rating, grid_text = _explain_grid(grid_dist, float(breakdown.grid_distance_score))
    slope_rating, slope_text = _explain_slope(slope, float(breakdown.slope_score))
    infra_rating, infra_text = _explain_infrastructure(road_dist, float(breakdown.infrastructure_score))

    components = [
        {
            "key": "solar",
            "label": "Solar Irradiance",
            "raw_value": irr,
            "unit": "kWh/m²/day",
            "score": float(breakdown.solar_irradiance_score),
            "weight": breakdown.weights_used["solar"],
            "weighted_contribution": float(breakdown.weighted_contributions["solar"]),
            "rating": solar_rating,
            "explanation": solar_text,
        },
        {
            "key": "area",
            "label": "Available Land Area",
            "raw_value": area,
            "unit": "m²",
            "score": float(breakdown.area_score),
            "weight": breakdown.weights_used["area"],
            "weighted_contribution": float(breakdown.weighted_contributions["area"]),
            "rating": area_rating,
            "explanation": area_text,
        },
        {
            "key": "grid",
            "label": "Grid Distance",
            "raw_value": grid_dist,
            "unit": "km",
            "score": float(breakdown.grid_distance_score),
            "weight": breakdown.weights_used["grid"],
            "weighted_contribution": float(breakdown.weighted_contributions["grid"]),
            "rating": grid_rating,
            "explanation": grid_text,
        },
        {
            "key": "slope",
            "label": "Terrain Slope",
            "raw_value": slope,
            "unit": "degrees",
            "score": float(breakdown.slope_score),
            "weight": breakdown.weights_used["slope"],
            "weighted_contribution": float(breakdown.weighted_contributions["slope"]),
            "rating": slope_rating,
            "explanation": slope_text,
        },
        {
            "key": "infrastructure",
            "label": "Infrastructure Proximity",
            "raw_value": road_dist,
            "unit": "km",
            "score": float(breakdown.infrastructure_score),
            "weight": breakdown.weights_used["infrastructure"],
            "weighted_contribution": float(breakdown.weighted_contributions["infrastructure"]),
            "rating": infra_rating,
            "explanation": infra_text,
        },
    ]

    strengths: list[str] = []
    limitations: list[str] = []
    opportunities: list[str] = []

    for comp in components:
        if comp["score"] >= 80.0:
            strengths.append(f"{comp['label']} ({comp['score']:.2f}/100): {comp['explanation']}")
        elif comp["score"] < 60.0:
            limitations.append(f"{comp['label']} ({comp['score']:.2f}/100): {comp['explanation']}")

    if land_type in ("Wasteland", "Open Land", "Industrial"):
        strengths.append(f"Favorable land classification ({land_type}) simplifies non-agricultural conversion.")
    elif land_type in ("Hilly", "Forest Adjacent", "Near Water Body"):
        limitations.append(f"Land classification ({land_type}) requires environmental buffer and hydrological/topographic screening.")
    elif land_type == "Agricultural":
        opportunities.append("Consider dual-use agrivoltaics or lease aggregation to preserve local agricultural productivity.")

    if grid_dist > 3.0 and float(breakdown.solar_irradiance_score) >= 75.0:
        opportunities.append("Evaluate co-located battery storage (BESS) or shared collector substation with nearby sites to amortize grid tie-in costs.")
    if 5.0 < slope <= 15.0:
        opportunities.append("Use terrain-following single-axis trackers or fixed-tilt tables with stepped foundations to minimize grading.")
    if area < 50000 and float(breakdown.solar_irradiance_score) >= 80.0:
        opportunities.append("Assess adjacent parcel acquisition to scale above 50,000 m² (~5 MW+) and unlock utility-scale EPC pricing.")
    if road_dist > 1.5:
        opportunities.append("Plan modular pre-assembled skid deliveries and temporary gravel access grading ahead of main piling work.")
    if elevation > 700:
        opportunities.append(f"High site elevation ({elevation} m) can reduce ambient cell operating temperatures and improve module efficiency.")

    if not strengths:
        strengths.append("Site meets baseline geographic coordinates and telemetry completeness for multi-criteria screening.")
    if not limitations:
        limitations.append("No major technical parameter penalties detected under the current scoring thresholds.")
    if not opportunities:
        opportunities.append("Proceed directly to geotechnical bore testing, grid capacity verification, and detailed PVsyst yield modeling.")

    return {
        "estimated_capacity_mw": estimate_capacity_mw(area),
        "components": components,
        "strengths": strengths,
        "limitations": limitations,
        "improvement_opportunities": opportunities,
    }
