"""REST API views for Solar Intelligence Platform."""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from typing import Any

from django.db import connection
from django.http import HttpResponse
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.models import AiSiteAdvice, AnalysisParameter, AnalysisResult, AnalysisRun
from apps.analysis.service import (
    ensure_default_parameters,
    execute_analysis,
    get_active_weights,
    get_latest_run,
)
from apps.analytics.queries import (
    get_filtered_sites_context,
    load_scored_sites,
    resolve_run,
    strip_internal_keys,
)
from apps.analytics.serializers import (
    AiAdvisorRequestSerializer,
    AnalyzeRequestSerializer,
    SiteImportSerializer,
)
from apps.imports.services import CSVImportError, import_sites_from_csv
from apps.sites.models import Site
from apps.sites.spatial import find_nearby_sites, get_spatial_capabilities
from services.ai_advisor import (
    AiAdvisorConfigurationError,
    AiAdvisorUpstreamError,
    generate_gemini_site_advice,
)
from services.explainability import estimate_capacity_mw, generate_site_explanation
from services.scoring import DEFAULT_WEIGHTS, SUITABILITY_CATEGORIES, SuitabilityScorer

MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection when exporting text cells to CSV."""
    if isinstance(value, str) and value.startswith(CSV_FORMULA_PREFIXES):
        return "'" + value
    return value


def _serialize_analysis_run(run: AnalysisRun) -> dict[str, Any]:
    return {
        "run_id": run.run_id,
        "name": run.name,
        "weights_snapshot": run.weights_snapshot,
        "is_default": run.is_default,
        "sites_analyzed": run.sites_analyzed,
        "average_score": float(run.average_score),
        "created_at": run.created_at.isoformat(),
    }


def _parse_pagination(query_params) -> tuple[int, int]:
    """Support both limit/offset and page/page_size pagination styles."""
    raw_limit = query_params.get("limit") or query_params.get("page_size")
    raw_offset = query_params.get("offset")
    raw_page = query_params.get("page")

    limit = 50
    if raw_limit is not None and str(raw_limit).strip() != "":
        try:
            limit = int(raw_limit)
        except ValueError as exc:
            raise ValidationError({"limit": "limit must be an integer."}) from exc
        if limit < 1 or limit > 500:
            raise ValidationError({"limit": "limit must be between 1 and 500."})

    offset = 0
    if raw_offset is not None and str(raw_offset).strip() != "":
        try:
            offset = int(raw_offset)
        except ValueError as exc:
            raise ValidationError({"offset": "offset must be an integer."}) from exc
        if offset < 0:
            raise ValidationError({"offset": "offset must be >= 0."})
    elif raw_page is not None and str(raw_page).strip() != "":
        try:
            page = int(raw_page)
        except ValueError as exc:
            raise ValidationError({"page": "page must be an integer."}) from exc
        if page < 1:
            raise ValidationError({"page": "page must be >= 1."})
        offset = (page - 1) * limit

    return limit, offset


class HealthCheckView(APIView):
    """Health and spatial capability diagnostics endpoint."""

    @extend_schema(summary="Health check and spatial backend diagnostics")
    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
        latest_run = get_latest_run()
        return Response(
            {
                "status": "healthy",
                "total_sites": Site.objects.count(),
                "total_analysis_runs": AnalysisRun.objects.count(),
                "latest_run_id": latest_run.run_id if latest_run else None,
                "spatial": get_spatial_capabilities(),
            }
        )


class SiteListView(APIView):
    """List sites with filtering, sorting, spatial filtering, and pagination."""

    @extend_schema(
        summary="List solar sites with scores, filters, sorting, and pagination",
        parameters=[
            OpenApiParameter("search", str, description="Filter by site name or region"),
            OpenApiParameter("region", str, description="Exact region filter"),
            OpenApiParameter("land_type", str, description="Exact land type filter"),
            OpenApiParameter("category", str, description="Suitability category (Excellent, Good, Moderate, Poor, Very Poor)"),
            OpenApiParameter("min_score", float, description="Minimum suitability score (0-100)"),
            OpenApiParameter("max_score", float, description="Maximum suitability score (0-100)"),
            OpenApiParameter("sort_by", str, description="Field to sort by"),
            OpenApiParameter("order", str, description="Sort order: asc or desc"),
            OpenApiParameter("limit", int, description="Page size (1-500)"),
            OpenApiParameter("offset", int, description="Pagination offset"),
            OpenApiParameter("run_id", int, description="Optional AnalysisRun ID"),
        ],
    )
    def get(self, request):
        run, _, filtered, weights_used = get_filtered_sites_context(request.query_params)
        limit, offset = _parse_pagination(request.query_params)

        total_count = len(filtered)
        paged = strip_internal_keys(filtered[offset : offset + limit])

        return Response(
            {
                "count": len(paged),
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "run_id": run.run_id if run else None,
                "run_name": run.name if run else "Active Configuration",
                "weights": weights_used,
                "results": paged,
            }
        )


class SiteMapView(APIView):
    """Unpaginated site coordinates and GeoJSON FeatureCollection for Leaflet rendering."""

    @extend_schema(summary="Get all filtered site markers and GeoJSON FeatureCollection for map")
    def get(self, request):
        run, _, filtered_raw, weights_used = get_filtered_sites_context(request.query_params)
        filtered = strip_internal_keys(filtered_raw)

        features = [
            {
                "type": "Feature",
                "id": item["site_id"],
                "geometry": {
                    "type": "Point",
                    "coordinates": [item["longitude"], item["latitude"]],
                },
                "properties": {
                    "site_id": item["site_id"],
                    "site_name": item["site_name"],
                    "region": item["region"],
                    "land_type": item["land_type"],
                    "total_suitability_score": item["total_suitability_score"],
                    "category": item["category"],
                    "category_color": item["category_color"],
                    "category_hex": item["category_hex"],
                    "area_sqm": item["area_sqm"],
                    "estimated_capacity_mw": item["estimated_capacity_mw"],
                    "solar_irradiance_kwh": item["solar_irradiance_kwh"],
                    "grid_distance_km": item["grid_distance_km"],
                    "slope_degrees": item["slope_degrees"],
                    "road_distance_km": item["road_distance_km"],
                    "rank": item["rank"],
                },
            }
            for item in filtered
        ]

        bounds = None
        if filtered:
            lats = [s["latitude"] for s in filtered]
            lngs = [s["longitude"] for s in filtered]
            bounds = [[min(lats), min(lngs)], [max(lats), max(lngs)]]

        return Response(
            {
                "count": len(filtered),
                "run_id": run.run_id if run else None,
                "weights": weights_used,
                "spatial": get_spatial_capabilities(),
                "bounds": bounds,
                "sites": filtered,
                "geojson": {
                    "type": "FeatureCollection",
                    "features": features,
                },
            }
        )


class SiteTopRankedView(APIView):
    """Return top-ranked solar sites."""

    @extend_schema(summary="Get top-ranked solar sites")
    def get(self, request):
        run = resolve_run(request.query_params.get("run_id"))
        raw_limit = request.query_params.get("limit", 10)
        try:
            limit = int(raw_limit)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"limit": "limit must be an integer."}) from exc
        if limit < 1 or limit > 100:
            raise ValidationError({"limit": "limit must be between 1 and 100."})

        rows, weights_used = load_scored_sites(run)
        top_rows = strip_internal_keys(rows[:limit])
        return Response(
            {
                "count": len(top_rows),
                "run_id": run.run_id if run else None,
                "weights": weights_used,
                "results": top_rows,
            }
        )


class SiteDetailView(APIView):
    """Detailed site profile, component breakdown, rule-based explainability, and nearby sites."""

    @extend_schema(summary="Get detailed site analysis, explainable breakdown, and nearby sites")
    def get(self, request, site_id: int):
        site = Site.objects.filter(site_id=site_id).first()
        if site is None:
            raise NotFound(f"Site #{site_id} was not found.")

        run = resolve_run(request.query_params.get("run_id"))
        rows, weights_used = load_scored_sites(run)
        row_map = {r["site_id"]: r for r in rows}
        site_row = row_map.get(site_id)

        scorer = SuitabilityScorer(weights_used)
        breakdown = scorer.score_site(site.to_metric_dict())
        explanation = generate_site_explanation(site.to_metric_dict(), breakdown)

        # Nearby sites within 30 km using PostGIS or Haversine fallback
        all_sites = [r["_site_obj"] for r in rows]
        nearby_pairs = find_nearby_sites(
            all_sites,
            float(site.latitude),
            float(site.longitude),
            radius_km=30.0,
            exclude_site_id=site.site_id,
            limit=5,
        )
        nearby_sites = [
            {
                "site_id": s.site_id,
                "site_name": s.site_name,
                "distance_km": dist_km,
                "total_suitability_score": row_map[s.site_id]["total_suitability_score"],
                "category": row_map[s.site_id]["category"],
                "category_hex": row_map[s.site_id]["category_hex"],
                "latitude": float(s.latitude),
                "longitude": float(s.longitude),
            }
            for s, dist_km in nearby_pairs
            if s.site_id in row_map
        ]

        # Historical results for this site across runs
        history_qs = (
            AnalysisResult.objects.filter(site=site)
            .select_related("run")
            .order_by("-analysis_timestamp", "-result_id")[:20]
        )
        history = [
            {
                "result_id": res.result_id,
                "run_id": res.run_id,
                "run_name": res.run.name if res.run else "Ad-hoc Run",
                "total_suitability_score": float(res.total_suitability_score),
                "solar_irradiance_score": float(res.solar_irradiance_score),
                "area_score": float(res.area_score),
                "grid_distance_score": float(res.grid_distance_score),
                "slope_score": float(res.slope_score),
                "infrastructure_score": float(res.infrastructure_score),
                "weights_snapshot": res.parameters_snapshot,
                "analysis_timestamp": res.analysis_timestamp.isoformat(),
            }
            for res in history_qs
        ]

        return Response(
            {
                "site": {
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
                    "created_at": site.created_at.isoformat(),
                    "updated_at": site.updated_at.isoformat(),
                },
                "analysis": {
                    "run_id": run.run_id if run else None,
                    "run_name": run.name if run else "Active Configuration",
                    "rank": site_row["rank"] if site_row else None,
                    "total_sites": len(rows),
                    **breakdown.to_dict(),
                },
                "explainability": explanation,
                "nearby_sites": nearby_sites,
                "history": history,
            }
        )


class AnalyzeView(APIView):
    """Validate custom weights and preview or persist recalculated site suitability scores."""

    @extend_schema(
        summary="Recalculate site suitability scores with custom weights",
        request=AnalyzeRequestSerializer,
    )
    def post(self, request):
        serializer = AnalyzeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        preview = validated["preview"]
        result = execute_analysis(
            weights=validated["weights"],
            name=validated.get("name"),
            preview=preview,
            is_default=False,
            update_active_weights=validated["update_active_weights"] and not preview,
        )
        return Response(result, status=status.HTTP_200_OK if preview else status.HTTP_201_CREATED)


class AnalysisHistoryListView(APIView):
    """List saved scoring analysis runs."""

    @extend_schema(summary="List historical scoring analysis runs")
    def get(self, request):
        runs = list(AnalysisRun.objects.all().order_by("-created_at", "-run_id")[:50])
        return Response(
            {
                "count": len(runs),
                "results": [_serialize_analysis_run(r) for r in runs],
            }
        )


class AnalysisHistoryDetailView(APIView):
    """Inspect a specific historical AnalysisRun and all site rankings within it."""

    @extend_schema(summary="Get details and site scores for a specific historical analysis run")
    def get(self, request, run_id: int):
        run = AnalysisRun.objects.filter(run_id=run_id).first()
        if run is None:
            raise NotFound(f"AnalysisRun #{run_id} was not found.")

        rows, weights_used = load_scored_sites(run)
        return Response(
            {
                "run_id": run.run_id,
                "name": run.name,
                "weights_snapshot": weights_used,
                "is_default": run.is_default,
                "sites_analyzed": run.sites_analyzed,
                "average_score": float(run.average_score),
                "created_at": run.created_at.isoformat(),
                "rankings": strip_internal_keys(rows),
            }
        )


class ConfigurationWeightsView(APIView):
    """Retrieve active and default scoring weights."""

    @extend_schema(summary="Get active and default scoring parameter weights")
    def get(self, request):
        ensure_default_parameters()
        params = AnalysisParameter.objects.all().order_by("param_id")
        return Response(
            {
                "active_weights": get_active_weights(),
                "default_weights": DEFAULT_WEIGHTS,
                "parameters": [
                    {
                        "param_id": p.param_id,
                        "parameter_name": p.parameter_name,
                        "weight_value": float(p.weight_value),
                        "description": p.description,
                        "is_active": p.is_active,
                        "updated_at": p.updated_at.isoformat(),
                    }
                    for p in params
                ],
            }
        )


class StatisticsView(APIView):
    """Compute real database summary statistics, distributions, regional & land-type breakdowns."""

    @extend_schema(summary="Get comprehensive geospatial and scoring statistics")
    def get(self, request):
        run, all_rows, filtered, weights_used = get_filtered_sites_context(request.query_params)
        clean_rows = strip_internal_keys(filtered)

        total_sites = len(clean_rows)
        if total_sites == 0:
            return Response(
                {
                    "run_id": run.run_id if run else None,
                    "run_name": run.name if run else "Active Configuration",
                    "weights": weights_used,
                    "kpis": {
                        "total_sites": 0,
                        "average_score": 0.0,
                        "min_score": 0.0,
                        "max_score": 0.0,
                        "excellent_sites": 0,
                        "good_sites": 0,
                        "moderate_sites": 0,
                        "poor_sites": 0,
                        "very_poor_sites": 0,
                        "recommended_land_area_sqm": 0,
                        "total_land_area_sqm": 0,
                        "recommended_capacity_mw": 0.0,
                        "highest_scoring_site": None,
                    },
                    "score_distribution": [],
                    "category_distribution": [],
                    "top_sites": [],
                    "bottom_sites": [],
                    "regional_distribution": [],
                    "land_type_distribution": [],
                    "parameter_averages": {},
                    "irradiance_comparison": [],
                    "recent_activity": [],
                    "filter_options": {"regions": [], "land_types": []},
                }
            )

        # Ensure rank order (descending score) for top/bottom slices
        by_score_desc = sorted(clean_rows, key=lambda r: (-r["total_suitability_score"], r["site_id"]))
        by_score_asc = list(reversed(by_score_desc))

        scores = [r["total_suitability_score"] for r in by_score_desc]
        avg_score = round(sum(scores) / total_sites, 2)

        category_order = [tier["category"] for tier in SUITABILITY_CATEGORIES]
        category_colors = {tier["category"]: tier["hex"] for tier in SUITABILITY_CATEGORIES}
        category_counts: dict[str, int] = {c: 0 for c in category_order}
        for r in by_score_desc:
            category_counts[r["category"]] += 1

        recommended_rows = [r for r in by_score_desc if r["total_suitability_score"] >= 60.0]
        recommended_area = sum(r["area_sqm"] for r in recommended_rows)
        total_area = sum(r["area_sqm"] for r in by_score_desc)

        bands = [
            ("80-100 (Excellent)", 80.0, 100.01, category_colors["Excellent"]),
            ("60-79 (Good)", 60.0, 80.0, category_colors["Good"]),
            ("40-59 (Moderate)", 40.0, 60.0, category_colors["Moderate"]),
            ("20-39 (Poor)", 20.0, 40.0, category_colors["Poor"]),
            ("0-19 (Very Poor)", 0.0, 20.0, category_colors["Very Poor"]),
        ]
        score_distribution = [
            {
                "label": label,
                "count": sum(1 for s in scores if low <= s < high),
                "color": color,
            }
            for label, low, high, color in bands
        ]

        category_distribution = [
            {
                "category": cat,
                "count": category_counts[cat],
                "percentage": round((category_counts[cat] / total_sites) * 100.0, 1),
                "color": category_colors[cat],
            }
            for cat in category_order
        ]

        # Regional aggregation
        region_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        land_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in by_score_desc:
            region_groups[r["region"]].append(r)
            land_groups[r["land_type"]].append(r)

        regional_distribution = sorted(
            [
                {
                    "region": reg,
                    "site_count": len(items),
                    "avg_score": round(sum(i["total_suitability_score"] for i in items) / len(items), 2),
                    "max_score": max(i["total_suitability_score"] for i in items),
                    "min_score": min(i["total_suitability_score"] for i in items),
                    "total_area_sqm": sum(i["area_sqm"] for i in items),
                    "avg_irradiance_kwh": round(sum(i["solar_irradiance_kwh"] for i in items) / len(items), 2),
                }
                for reg, items in region_groups.items()
            ],
            key=lambda x: -x["avg_score"],
        )

        land_type_distribution = sorted(
            [
                {
                    "land_type": lt,
                    "site_count": len(items),
                    "avg_score": round(sum(i["total_suitability_score"] for i in items) / len(items), 2),
                    "max_score": max(i["total_suitability_score"] for i in items),
                    "total_area_sqm": sum(i["area_sqm"] for i in items),
                }
                for lt, items in land_groups.items()
            ],
            key=lambda x: -x["avg_score"],
        )

        parameter_averages = {
            "solar_irradiance_score": round(sum(r["solar_irradiance_score"] for r in by_score_desc) / total_sites, 2),
            "area_score": round(sum(r["area_score"] for r in by_score_desc) / total_sites, 2),
            "grid_distance_score": round(sum(r["grid_distance_score"] for r in by_score_desc) / total_sites, 2),
            "slope_score": round(sum(r["slope_score"] for r in by_score_desc) / total_sites, 2),
            "infrastructure_score": round(sum(r["infrastructure_score"] for r in by_score_desc) / total_sites, 2),
            "raw_solar_irradiance_kwh": round(sum(r["solar_irradiance_kwh"] for r in by_score_desc) / total_sites, 2),
            "raw_area_sqm": round(sum(r["area_sqm"] for r in by_score_desc) / total_sites, 0),
            "raw_grid_distance_km": round(sum(r["grid_distance_km"] for r in by_score_desc) / total_sites, 2),
            "raw_slope_degrees": round(sum(r["slope_degrees"] for r in by_score_desc) / total_sites, 2),
            "raw_road_distance_km": round(sum(r["road_distance_km"] for r in by_score_desc) / total_sites, 2),
        }

        irradiance_comparison = [
            {
                "site_id": r["site_id"],
                "site_name": r["site_name"],
                "solar_irradiance_kwh": r["solar_irradiance_kwh"],
                "solar_irradiance_score": r["solar_irradiance_score"],
                "total_suitability_score": r["total_suitability_score"],
                "land_type": r["land_type"],
            }
            for r in by_score_desc[:12]
        ]

        recent_runs = AnalysisRun.objects.all().order_by("-created_at", "-run_id")[:8]
        recent_activity = [_serialize_analysis_run(r) for r in recent_runs]

        # All distinct filter options across the full dataset
        all_regions = sorted({r["region"] for r in all_rows})
        all_land_types = sorted({r["land_type"] for r in all_rows})

        return Response(
            {
                "run_id": run.run_id if run else None,
                "run_name": run.name if run else "Active Configuration",
                "weights": weights_used,
                "kpis": {
                    "total_sites": total_sites,
                    "average_score": avg_score,
                    "min_score": min(scores),
                    "max_score": max(scores),
                    "excellent_sites": category_counts["Excellent"],
                    "good_sites": category_counts["Good"],
                    "moderate_sites": category_counts["Moderate"],
                    "poor_sites": category_counts["Poor"],
                    "very_poor_sites": category_counts["Very Poor"],
                    "recommended_land_area_sqm": recommended_area,
                    "total_land_area_sqm": total_area,
                    "recommended_capacity_mw": round(recommended_area / 10000.0, 2),
                    "highest_scoring_site": {
                        "site_id": by_score_desc[0]["site_id"],
                        "site_name": by_score_desc[0]["site_name"],
                        "total_suitability_score": by_score_desc[0]["total_suitability_score"],
                        "region": by_score_desc[0]["region"],
                        "land_type": by_score_desc[0]["land_type"],
                    },
                },
                "score_distribution": score_distribution,
                "category_distribution": category_distribution,
                "top_sites": by_score_desc[:10],
                "bottom_sites": by_score_asc[:10],
                "regional_distribution": regional_distribution,
                "land_type_distribution": land_type_distribution,
                "parameter_averages": parameter_averages,
                "irradiance_comparison": irradiance_comparison,
                "recent_activity": recent_activity,
                "filter_options": {
                    "regions": all_regions,
                    "land_types": all_land_types,
                },
            }
        )


class ExportView(APIView):
    """Export filtered and scored sites as downloadable CSV or JSON."""

    @extend_schema(
        summary="Export filtered suitability results as CSV or JSON",
        parameters=[
            OpenApiParameter("format", str, description="csv or json (default: csv)"),
            OpenApiParameter("search", str),
            OpenApiParameter("region", str),
            OpenApiParameter("land_type", str),
            OpenApiParameter("category", str),
            OpenApiParameter("min_score", float),
            OpenApiParameter("max_score", float),
            OpenApiParameter("run_id", int),
        ],
    )
    def get(self, request):
        export_format = str(request.query_params.get("format", "csv")).strip().lower()
        if export_format not in {"csv", "json"}:
            raise ValidationError({"format": "format must be either 'csv' or 'json'."})

        run, _, filtered_raw, weights_used = get_filtered_sites_context(request.query_params)
        filtered = strip_internal_keys(filtered_raw)

        if export_format == "json":
            payload = {
                "exported_count": len(filtered),
                "run_id": run.run_id if run else None,
                "run_name": run.name if run else "Active Configuration",
                "weights": weights_used,
                "sites": filtered,
            }
            response = HttpResponse(
                json.dumps(payload, indent=2),
                content_type="application/json",
            )
            response["Content-Disposition"] = 'attachment; filename="solar_sites_export.json"'
            return response

        output = io.StringIO()
        fieldnames = [
            "rank",
            "site_id",
            "site_name",
            "region",
            "land_type",
            "latitude",
            "longitude",
            "area_sqm",
            "estimated_capacity_mw",
            "solar_irradiance_kwh",
            "grid_distance_km",
            "slope_degrees",
            "road_distance_km",
            "elevation_m",
            "solar_irradiance_score",
            "area_score",
            "grid_distance_score",
            "slope_score",
            "infrastructure_score",
            "total_suitability_score",
            "category",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in filtered:
            writer.writerow({key: _sanitize_csv_cell(row.get(key)) for key in fieldnames})

        response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="solar_sites_export.csv"'
        return response


class DataImportView(APIView):
    """Upload and validate a CSV dataset of solar candidate sites."""

    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Upload and import a solar sites CSV file",
        request=SiteImportSerializer,
    )
    def post(self, request):
        if "file" not in request.FILES:
            raise ValidationError({"file": "Please upload a CSV file under form field 'file'."})

        uploaded_file = request.FILES["file"]
        if not uploaded_file.name.lower().endswith(".csv"):
            raise ValidationError({"file": "Only .csv files are supported."})
        if uploaded_file.size > MAX_CSV_UPLOAD_BYTES:
            raise ValidationError({"file": f"CSV file exceeds maximum allowed size of {MAX_CSV_UPLOAD_BYTES // (1024 * 1024)} MB."})

        raw_recalc = str(request.data.get("recalculate", "true")).strip().lower()
        recalculate = raw_recalc not in {"0", "false", "no"}

        try:
            report = import_sites_from_csv(uploaded_file, recalculate=recalculate, dry_run=False)
        except CSVImportError as exc:
            raise ValidationError({"file": str(exc)}) from exc

        return Response(
            {
                "message": "CSV import processed.",
                **report.to_dict(),
            },
            status=status.HTTP_201_CREATED if report.imported_count > 0 else status.HTTP_200_OK,
        )


def _format_advice_response(advice: AiSiteAdvice, *, cached: bool, total_suitability_score: float, category: str) -> dict[str, Any]:
    return {
        "site_id": advice.site_id,
        "run_id": advice.run_id,
        "model": advice.model_name,
        "cached": cached,
        "scores_locked": True,
        "deterministic_score": total_suitability_score,
        "deterministic_category": category,
        "generated_at": advice.updated_at.isoformat(),
        "advice": advice.advice_payload,
    }


class SiteAiAdvisorView(APIView):
    """Retrieve cached or generate Google Gemini AI Solar Site Advisor briefings."""

    @extend_schema(summary="Get cached AI Solar Site Advisor briefing for a site and run")
    def get(self, request, site_id: int):
        site = Site.objects.filter(site_id=site_id).first()
        if site is None:
            raise NotFound(f"Site #{site_id} was not found.")

        run = resolve_run(request.query_params.get("run_id"))
        weights_used = run.weights_snapshot if run else get_active_weights()
        breakdown = SuitabilityScorer(weights_used).score_site(site.to_metric_dict())

        advice = AiSiteAdvice.objects.filter(site=site, run=run).first()
        if advice is None:
            return Response(
                {
                    "site_id": site.site_id,
                    "run_id": run.run_id if run else None,
                    "cached": False,
                    "scores_locked": True,
                    "deterministic_score": float(breakdown.total_suitability_score),
                    "deterministic_category": breakdown.category,
                    "advice": None,
                }
            )

        return Response(
            _format_advice_response(
                advice,
                cached=True,
                total_suitability_score=float(breakdown.total_suitability_score),
                category=breakdown.category,
            )
        )

    @extend_schema(
        summary="Generate (or refresh) AI Solar Site Advisor briefing using Google Gemini",
        request=AiAdvisorRequestSerializer,
    )
    def post(self, request, site_id: int):
        site = Site.objects.filter(site_id=site_id).first()
        if site is None:
            raise NotFound(f"Site #{site_id} was not found.")

        serializer = AiAdvisorRequestSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        run_id_param = serializer.validated_data.get("run_id") or request.query_params.get("run_id")
        refresh = serializer.validated_data.get("refresh", False)

        run = resolve_run(run_id_param)
        rows, weights_used = load_scored_sites(run)
        row_map = {r["site_id"]: r for r in rows}
        site_row = row_map.get(site_id)

        breakdown = SuitabilityScorer(weights_used).score_site(site.to_metric_dict())

        if not refresh:
            existing = AiSiteAdvice.objects.filter(site=site, run=run).first()
            if existing is not None:
                return Response(
                    _format_advice_response(
                        existing,
                        cached=True,
                        total_suitability_score=float(breakdown.total_suitability_score),
                        category=breakdown.category,
                    )
                )

        explainability = generate_site_explanation(site.to_metric_dict(), breakdown)
        site_payload = {
            "site_id": site.site_id,
            "site_name": site.site_name,
            "region": site.region,
            "land_type": site.land_type,
            "latitude": float(site.latitude),
            "longitude": float(site.longitude),
            "area_sqm": int(site.area_sqm),
            "solar_irradiance_kwh": float(site.solar_irradiance_kwh),
            "grid_distance_km": float(site.grid_distance_km),
            "slope_degrees": float(site.slope_degrees),
            "road_distance_km": float(site.road_distance_km),
            "elevation_m": int(site.elevation_m),
        }

        try:
            advice_payload, model_name = generate_gemini_site_advice(
                site_payload,
                breakdown,
                explainability,
                rank=site_row["rank"] if site_row else None,
                total_sites=len(rows),
            )
        except AiAdvisorConfigurationError as exc:
            return Response(
                {"error": "ai_not_configured", "message": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except AiAdvisorUpstreamError as exc:
            return Response(
                {"error": "ai_upstream_error", "message": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        advice_obj, _ = AiSiteAdvice.objects.update_or_create(
            site=site,
            run=run,
            defaults={
                "model_name": model_name,
                "weights_snapshot": weights_used,
                "advice_payload": advice_payload,
            },
        )
        return Response(
            _format_advice_response(
                advice_obj,
                cached=False,
                total_suitability_score=float(breakdown.total_suitability_score),
                category=breakdown.category,
            ),
            status=status.HTTP_201_CREATED,
        )
