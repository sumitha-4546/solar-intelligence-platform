"""
Shared query, filtering, ranking, and aggregation helpers for Analytics APIs.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from rest_framework.exceptions import NotFound, ValidationError

from apps.analysis.models import AnalysisResult, AnalysisRun
from apps.analysis.service import get_active_weights, get_latest_run
from apps.sites.models import Site
from apps.sites.spatial import find_nearby_sites
from services.explainability import estimate_capacity_mw
from services.scoring import DEFAULT_WEIGHTS, SuitabilityScorer, classify_suitability


ALLOWED_SORT_FIELDS = {
    "site_id",
    "site_name",
    "total_suitability_score",
    "solar_irradiance_kwh",
    "area_sqm",
    "grid_distance_km",
    "slope_degrees",
    "road_distance_km",
    "elevation_m",
    "region",
    "land_type",
    "rank",
}


def resolve_run(run_id_param: str | int | None) -> AnalysisRun | None:
    """Resolve explicit `run_id` or return the latest AnalysisRun."""
    if run_id_param is None or str(run_id_param).strip() == "":
        return get_latest_run()
    try:
        run_id = int(run_id_param)
    except (TypeError, ValueError) as exc:
        raise ValidationError({"run_id": "run_id must be a positive integer."}) from exc
    if run_id < 1:
        raise ValidationError({"run_id": "run_id must be a positive integer."})
    run = AnalysisRun.objects.filter(run_id=run_id).first()
    if run is None:
        raise NotFound(f"AnalysisRun #{run_id} was not found.")
    return run


def _parse_optional_float(params: Mapping[str, Any], key: str, *, min_val: float | None = None, max_val: float | None = None) -> float | None:
    raw = params.get(key)
    if raw is None or str(raw).strip() == "":
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError({key: f"{key} must be a valid number."}) from exc
    if not math.isfinite(val):
        raise ValidationError({key: f"{key} must be a finite number."})
    if min_val is not None and val < min_val:
        raise ValidationError({key: f"{key} must be >= {min_val}."})
    if max_val is not None and val > max_val:
        raise ValidationError({key: f"{key} must be <= {max_val}."})
    return val


def load_scored_sites(run: AnalysisRun | None = None) -> tuple[list[dict[str, Any]], dict[str, float]]:
    """
    Load all Site records paired with their scores for `run` (or latest / active weights).
    Returns `(rows_with_rank, weights_used)` where rows are ordered by rank ascending.
    """
    sites = list(Site.objects.all().order_by("site_id"))
    if not sites:
        weights = run.weights_snapshot if run else get_active_weights()
        return [], weights

    results_by_site: dict[int, AnalysisResult] = {}
    if run is not None:
        results_by_site = {
            res.site_id: res
            for res in AnalysisResult.objects.filter(run=run)
        }
        weights_used = run.weights_snapshot
    else:
        weights_used = get_active_weights()

    scorer: SuitabilityScorer | None = None
    enriched: list[dict[str, Any]] = []

    for site in sites:
        res = results_by_site.get(site.site_id)
        if res is not None:
            total_score = float(res.total_suitability_score)
            solar_score = float(res.solar_irradiance_score)
            area_score = float(res.area_score)
            grid_score = float(res.grid_distance_score)
            slope_score = float(res.slope_score)
            infra_score = float(res.infrastructure_score)
            timestamp = res.analysis_timestamp.isoformat()
        else:
            if scorer is None:
                scorer = SuitabilityScorer(weights_used)
            bd = scorer.score_site(site.to_metric_dict())
            total_score = float(bd.total_suitability_score)
            solar_score = float(bd.solar_irradiance_score)
            area_score = float(bd.area_score)
            grid_score = float(bd.grid_distance_score)
            slope_score = float(bd.slope_score)
            infra_score = float(bd.infrastructure_score)
            timestamp = None

        cls = classify_suitability(total_score)
        enriched.append(
            {
                "site_id": site.site_id,
                "site_name": site.site_name,
                "latitude": float(site.latitude),
                "longitude": float(site.longitude),
                "area_sqm": int(site.area_sqm),
                "estimated_capacity_mw": estimate_capacity_mw(site.area_sqm),
                "solar_irradiance_kwh": float(site.solar_irradiance_kwh),
                "grid_distance_km": float(site.grid_distance_km),
                "slope_degrees": float(site.slope_degrees),
                "road_distance_km": float(site.road_distance_km),
                "elevation_m": int(site.elevation_m),
                "land_type": site.land_type,
                "region": site.region,
                "solar_irradiance_score": solar_score,
                "area_score": area_score,
                "grid_distance_score": grid_score,
                "slope_score": slope_score,
                "infrastructure_score": infra_score,
                "total_suitability_score": total_score,
                "category": cls["category"],
                "category_color": cls["color"],
                "category_hex": cls["hex"],
                "analysis_timestamp": timestamp,
                "_site_obj": site,
            }
        )

    enriched.sort(key=lambda r: (-r["total_suitability_score"], r["site_id"]))
    for idx, row in enumerate(enriched):
        row["rank"] = idx + 1

    return enriched, weights_used


def filter_and_sort_sites(
    rows: list[dict[str, Any]],
    query_params: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Apply search, attribute, score threshold, spatial radius, and sorting filters."""
    search = str(query_params.get("search", "")).strip().lower()
    region = str(query_params.get("region", "")).strip()
    land_type = str(query_params.get("land_type", "")).strip()
    category = str(query_params.get("category", "")).strip()

    min_score = _parse_optional_float(query_params, "min_score", min_val=0.0, max_val=100.0)
    max_score = _parse_optional_float(query_params, "max_score", min_val=0.0, max_val=100.0)
    if min_score is not None and max_score is not None and min_score > max_score:
        raise ValidationError({"min_score": "min_score cannot exceed max_score."})

    center_lat = _parse_optional_float(query_params, "lat", min_val=-90.0, max_val=90.0)
    center_lng = _parse_optional_float(query_params, "lng", min_val=-180.0, max_val=180.0)
    radius_km = _parse_optional_float(query_params, "radius_km", min_val=0.1, max_val=20000.0)

    spatial_distances: dict[int, float] | None = None
    if center_lat is not None or center_lng is not None or radius_km is not None:
        if center_lat is None or center_lng is None or radius_km is None:
            raise ValidationError(
                {"spatial": "lat, lng, and radius_km must all be provided together for spatial filtering."}
            )
        site_objs = [r["_site_obj"] for r in rows]
        nearby = find_nearby_sites(site_objs, center_lat, center_lng, radius_km)
        spatial_distances = {site.site_id: dist for site, dist in nearby}

    filtered: list[dict[str, Any]] = []
    for row in rows:
        if search and search not in row["site_name"].lower() and search not in row["region"].lower():
            continue
        if region and row["region"].lower() != region.lower():
            continue
        if land_type and row["land_type"].lower() != land_type.lower():
            continue
        if category and row["category"].lower() != category.lower():
            continue
        if min_score is not None and row["total_suitability_score"] < min_score:
            continue
        if max_score is not None and row["total_suitability_score"] > max_score:
            continue
        if spatial_distances is not None:
            if row["site_id"] not in spatial_distances:
                continue
            row = {**row, "distance_from_center_km": spatial_distances[row["site_id"]]}
        filtered.append(row)

    sort_by = str(query_params.get("sort_by", "total_suitability_score")).strip() or "total_suitability_score"
    if sort_by not in ALLOWED_SORT_FIELDS:
        raise ValidationError(
            {"sort_by": f"Invalid sort_by field '{sort_by}'. Allowed: {', '.join(sorted(ALLOWED_SORT_FIELDS))}."}
        )

    default_order = "asc" if sort_by in {"site_id", "site_name", "rank", "grid_distance_km", "slope_degrees", "road_distance_km"} else "desc"
    order = str(query_params.get("order", default_order)).strip().lower() or default_order
    if order not in {"asc", "desc"}:
        raise ValidationError({"order": "order must be 'asc' or 'desc'."})

    reverse = order == "desc"
    filtered.sort(
        key=lambda r: (
            r[sort_by].lower() if isinstance(r[sort_by], str) else r[sort_by],
            r["site_id"],
        ),
        reverse=reverse,
    )
    return filtered


def strip_internal_keys(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove non-serializable ORM instances from response dictionaries."""
    return [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows]


def get_filtered_sites_context(query_params: Mapping[str, Any]) -> tuple[AnalysisRun | None, list[dict[str, Any]], list[dict[str, Any]], dict[str, float]]:
    """Shared pipeline: resolve run, load all scored sites, and apply filters/sorting."""
    run = resolve_run(query_params.get("run_id"))
    all_rows, weights_used = load_scored_sites(run)
    filtered = filter_and_sort_sites(all_rows, query_params)
    return run, all_rows, filtered, weights_used
