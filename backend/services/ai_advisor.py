"""
AI Solar Site Advisor Service powered by Google Gemini.

Strictly advisory: consumes pre-computed site metrics and deterministic scores
from SuitabilityScorer and never calculates or modifies scores.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Literal, Mapping

from django.conf import settings
from pydantic import BaseModel, Field

from services.scoring import ScoringBreakdown

logger = logging.getLogger(__name__)


class AiAdvisorConfigurationError(RuntimeError):
    """Raised when Gemini AI Advisor is not configured."""


class AiAdvisorUpstreamError(RuntimeError):
    """Raised when Google Gemini fails or returns an invalid advisory payload."""


class InvestmentReadinessSchema(BaseModel):
    status: Literal[
        "High Readiness",
        "Conditional Readiness",
        "Needs Mitigation",
        "Not Recommended",
    ]
    summary: str = Field(min_length=15)
    key_next_steps: list[str] = Field(min_length=2, max_length=5)


class SolarAdvisorOutput(BaseModel):
    natural_language_explanation: str = Field(min_length=30)
    strengths: list[str] = Field(min_length=1, max_length=6)
    weaknesses_and_limitations: list[str] = Field(min_length=1, max_length=6)
    improvement_recommendations: list[str] = Field(min_length=1, max_length=6)
    infrastructure_recommendations: list[str] = Field(min_length=1, max_length=6)
    investment_readiness: InvestmentReadinessSchema


SYSTEM_INSTRUCTION = """
You are the AI Solar Site Advisor for Solar Intelligence, an enterprise renewable-energy GIS platform.

CRITICAL RULES:
1. The deterministic Python scoring engine is the SINGLE SOURCE OF TRUTH.
2. NEVER calculate, recalculate, alter, or suggest a different suitability score or component score.
   Always cite the exact pre-computed total score, category, rank, and component scores provided in the input JSON.
3. NEVER fabricate external weather measurements, PPA prices, land ownership records, or substation voltages
   that are not present in the provided input data.
4. Keep every bullet concise, specific to the site's actual numbers, and actionable for solar EPC / investment teams.
5. For investment_readiness.status, pick one of:
   - "High Readiness" (typically Excellent sites with minimal constraints)
   - "Conditional Readiness" (Good or Excellent sites with specific localized engineering/grid conditions)
   - "Needs Mitigation" (Moderate sites requiring targeted civil, grid, or parcel expansion measures)
   - "Not Recommended" (Poor or Very Poor sites where constraints outweigh solar yield)
""".strip()


def _build_grounding_payload(
    site_payload: Mapping[str, Any],
    breakdown: ScoringBreakdown,
    explainability: Mapping[str, Any],
    rank: int | None,
    total_sites: int,
) -> dict[str, Any]:
    return {
        "site": {
            "site_id": site_payload["site_id"],
            "site_name": site_payload["site_name"],
            "region": site_payload["region"],
            "land_type": site_payload["land_type"],
            "latitude": site_payload["latitude"],
            "longitude": site_payload["longitude"],
            "area_sqm": site_payload["area_sqm"],
            "estimated_capacity_mw": explainability["estimated_capacity_mw"],
            "solar_irradiance_kwh_per_m2_day": site_payload["solar_irradiance_kwh"],
            "grid_distance_km": site_payload["grid_distance_km"],
            "slope_degrees": site_payload["slope_degrees"],
            "road_distance_km": site_payload["road_distance_km"],
            "elevation_m": site_payload["elevation_m"],
        },
        "deterministic_scoring_locked": {
            "rank": rank,
            "total_sites": total_sites,
            "total_suitability_score": float(breakdown.total_suitability_score),
            "category": breakdown.category,
            "weights_used": breakdown.weights_used,
            "component_scores": {
                "solar_irradiance_score": float(breakdown.solar_irradiance_score),
                "area_score": float(breakdown.area_score),
                "grid_distance_score": float(breakdown.grid_distance_score),
                "slope_score": float(breakdown.slope_score),
                "infrastructure_score": float(breakdown.infrastructure_score),
            },
            "weighted_contributions": {
                k: float(v) for k, v in breakdown.weighted_contributions.items()
            },
            "rule_based_components": explainability["components"],
        },
    }


def generate_gemini_site_advice(
    site_payload: Mapping[str, Any],
    breakdown: ScoringBreakdown,
    explainability: Mapping[str, Any],
    *,
    rank: int | None,
    total_sites: int,
) -> tuple[dict[str, Any], str]:
    """
    Call Google Gemini to synthesize a structured advisory briefing from locked
    deterministic scores and site telemetry.
    """
    api_key = getattr(settings, "GEMINI_API_KEY", "").strip()
    if not api_key:
        raise AiAdvisorConfigurationError(
            "GEMINI_API_KEY is not configured on the backend server."
        )

    model_name = getattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    fallback_models = (
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.5-flash",
    )
    candidate_models = [model_name, *(m for m in fallback_models if m != model_name)]

    grounding = _build_grounding_payload(
        site_payload, breakdown, explainability, rank=rank, total_sites=total_sites
    )
    prompt = (
        "Analyze the following solar candidate site and its locked deterministic suitability "
        "assessment. Return structured JSON adhering strictly to the response schema.\n\n"
        f"{json.dumps(grounding, indent=2)}"
    )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=15000))
    response = None
    used_model = model_name
    last_exc: Exception | None = None

    for candidate in candidate_models:
        try:
            response = client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.2,
                    response_mime_type="application/json",
                    response_schema=SolarAdvisorOutput,
                ),
            )
            used_model = candidate
            break
        except Exception as exc:
            last_exc = exc
            err_msg = str(exc)
            if any(code in err_msg for code in ("503", "UNAVAILABLE", "429", "404", "NOT_FOUND")):
                logger.warning("Gemini model %s unavailable (%s); trying fallback.", candidate, err_msg[:120])
                continue
            logger.exception("Google Gemini API call failed for site #%s", site_payload.get("site_id"))
            raise AiAdvisorUpstreamError(f"Google Gemini request failed: {exc}") from exc

    if response is None:
        logger.error("All Gemini candidate models failed for site #%s: %s", site_payload.get("site_id"), last_exc)
        raise AiAdvisorUpstreamError(f"Google Gemini request failed: {last_exc}") from last_exc

    raw_text = getattr(response, "text", None)
    if not raw_text:
        raise AiAdvisorUpstreamError("Google Gemini returned an empty advisory response.")

    try:
        parsed = SolarAdvisorOutput.model_validate_json(raw_text)
    except Exception as exc:
        logger.warning("Gemini returned non-conforming JSON: %s", raw_text[:300])
        raise AiAdvisorUpstreamError(
            "Google Gemini returned an invalid structured response."
        ) from exc

    return parsed.model_dump(), used_model
