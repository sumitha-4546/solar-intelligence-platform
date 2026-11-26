"""Service layer for executing, previewing, and persisting suitability analysis runs."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Mapping

from django.db import transaction

from apps.analysis.models import AnalysisParameter, AnalysisResult, AnalysisRun
from apps.sites.models import Site
from services.scoring import (
    DEFAULT_WEIGHTS,
    FIVE_DECIMALS,
    PARAMETER_TO_CANONICAL,
    WEIGHT_PARAMETER_MAP,
    SuitabilityScorer,
    normalize_and_validate_weights,
)


DEFAULT_PARAMETER_DESCRIPTIONS: dict[str, str] = {
    "solar_irradiance_weight": "Weight for solar irradiance in suitability calculation",
    "area_weight": "Weight for available land area in suitability calculation",
    "grid_distance_weight": "Weight for distance to power grid in suitability calculation",
    "slope_weight": "Weight for terrain slope in suitability calculation",
    "infrastructure_weight": "Weight for road/infrastructure proximity in suitability calculation",
}


def ensure_default_parameters() -> dict[str, float]:
    """Seed the 5 default assessment weights into analysis_parameters if missing."""
    for canonical, param_name in WEIGHT_PARAMETER_MAP.items():
        AnalysisParameter.objects.get_or_create(
            parameter_name=param_name,
            defaults={
                "weight_value": Decimal(str(DEFAULT_WEIGHTS[canonical])).quantize(FIVE_DECIMALS),
                "description": DEFAULT_PARAMETER_DESCRIPTIONS[param_name],
                "is_active": True,
            },
        )
    return get_active_weights()


def get_active_weights() -> dict[str, float]:
    """Retrieve currently active parameter weights, falling back to assessment defaults."""
    params = AnalysisParameter.objects.filter(is_active=True)
    weights: dict[str, float] = {}
    for param in params:
        canonical = PARAMETER_TO_CANONICAL.get(param.parameter_name)
        if canonical:
            weights[canonical] = float(param.weight_value)
    if set(weights.keys()) == set(DEFAULT_WEIGHTS.keys()):
        try:
            return normalize_and_validate_weights(weights)
        except Exception:
            pass
    return dict(DEFAULT_WEIGHTS)


def _rank_map_for_run(run: AnalysisRun | None) -> dict[int, tuple[int, float]]:
    """Return {site_id: (rank, total_score)} for a given AnalysisRun."""
    if run is None:
        return {}
    rows = AnalysisResult.objects.filter(run=run).order_by(
        "-total_suitability_score", "site_id"
    ).values_list("site_id", "total_suitability_score")
    return {
        site_id: (idx + 1, float(total_score))
        for idx, (site_id, total_score) in enumerate(rows)
    }


def get_latest_run() -> AnalysisRun | None:
    return AnalysisRun.objects.order_by("-created_at", "-run_id").first()


def get_baseline_run() -> AnalysisRun | None:
    return (
        AnalysisRun.objects.filter(is_default=True).order_by("-created_at", "-run_id").first()
        or get_latest_run()
    )


def execute_analysis(
    weights: Mapping[str, Any] | None = None,
    *,
    name: str | None = None,
    preview: bool = False,
    is_default: bool = False,
    update_active_weights: bool = True,
) -> dict[str, Any]:
    """
    Validate weights, compute suitability scores for all sites, and either return a
    live preview or persist a new AnalysisRun + AnalysisResult batch atomically.
    """
    scorer = SuitabilityScorer(weights)
    sites = list(Site.objects.all().order_by("site_id"))

    baseline_run = get_baseline_run()
    baseline_ranks = _rank_map_for_run(baseline_run)

    latest_run = get_latest_run()
    if latest_run is not None and baseline_run is not None and latest_run.run_id == baseline_run.run_id:
        previous_ranks = baseline_ranks
    else:
        previous_ranks = _rank_map_for_run(latest_run)

    scored_rows: list[dict[str, Any]] = []
    for site in sites:
        breakdown = scorer.score_site(site.to_metric_dict())
        scored_rows.append(
            {
                "site": site,
                "breakdown": breakdown,
            }
        )

    scored_rows.sort(
        key=lambda item: (-float(item["breakdown"].total_suitability_score), item["site"].site_id)
    )

    avg_score = (
        round(
            sum(float(item["breakdown"].total_suitability_score) for item in scored_rows) / len(scored_rows),
            2,
        )
        if scored_rows
        else 0.0
    )

    run_record: AnalysisRun | None = None
    if not preview:
        run_name = (name or "").strip() or (
            "Default Assessment Baseline" if is_default else "Custom Weighted Analysis"
        )
        with transaction.atomic():
            if update_active_weights:
                ensure_default_parameters()
                for canonical, param_name in WEIGHT_PARAMETER_MAP.items():
                    AnalysisParameter.objects.filter(parameter_name=param_name).update(
                        weight_value=Decimal(str(scorer.weights[canonical])).quantize(
                            FIVE_DECIMALS, rounding=ROUND_HALF_UP
                        ),
                        is_active=True,
                    )

            run_record = AnalysisRun.objects.create(
                name=run_name,
                weights_snapshot=scorer.weights,
                is_default=is_default,
                sites_analyzed=len(scored_rows),
                average_score=Decimal(str(avg_score)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            )

            result_objects = [
                AnalysisResult(
                    site=item["site"],
                    run=run_record,
                    solar_irradiance_score=item["breakdown"].solar_irradiance_score,
                    area_score=item["breakdown"].area_score,
                    grid_distance_score=item["breakdown"].grid_distance_score,
                    slope_score=item["breakdown"].slope_score,
                    infrastructure_score=item["breakdown"].infrastructure_score,
                    total_suitability_score=item["breakdown"].total_suitability_score,
                    parameters_snapshot=scorer.weights,
                )
                for item in scored_rows
            ]
            AnalysisResult.objects.bulk_create(result_objects)

    rankings: list[dict[str, Any]] = []
    for idx, item in enumerate(scored_rows):
        new_rank = idx + 1
        site = item["site"]
        breakdown = item["breakdown"]
        new_score = float(breakdown.total_suitability_score)

        base_rank, base_score = baseline_ranks.get(site.site_id, (new_rank, new_score))
        prev_rank, prev_score = previous_ranks.get(site.site_id, (new_rank, new_score))

        rankings.append(
            {
                "site_id": site.site_id,
                "site_name": site.site_name,
                "region": site.region,
                "land_type": site.land_type,
                "rank": new_rank,
                "baseline_rank": base_rank,
                "rank_change_vs_baseline": base_rank - new_rank,
                "previous_rank": prev_rank,
                "rank_change_vs_previous": prev_rank - new_rank,
                "total_suitability_score": new_score,
                "baseline_score": base_score,
                "score_change_vs_baseline": round(new_score - base_score, 2),
                "score_change_vs_previous": round(new_score - prev_score, 2),
                "category": breakdown.category,
                "category_color": breakdown.category_color,
                "solar_irradiance_score": float(breakdown.solar_irradiance_score),
                "area_score": float(breakdown.area_score),
                "grid_distance_score": float(breakdown.grid_distance_score),
                "slope_score": float(breakdown.slope_score),
                "infrastructure_score": float(breakdown.infrastructure_score),
            }
        )

    return {
        "preview": preview,
        "run_id": run_record.run_id if run_record else None,
        "name": run_record.name if run_record else (name or "Preview"),
        "created_at": run_record.created_at.isoformat() if run_record else None,
        "weights": scorer.weights,
        "sites_analyzed": len(rankings),
        "average_score": avg_score,
        "baseline_average_score": float(baseline_run.average_score) if baseline_run else avg_score,
        "rankings": rankings,
    }
