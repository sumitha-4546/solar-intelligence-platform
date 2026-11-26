"""
Idempotent, validated CSV ingestion service using Pandas and PostgreSQL transactions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import IO, Any

import pandas as pd
from django.db import connection, transaction

from apps.analysis.models import AnalysisRun
from apps.analysis.service import ensure_default_parameters, execute_analysis, get_active_weights
from apps.sites.models import Site


REQUIRED_COLUMNS = [
    "site_name",
    "latitude",
    "longitude",
    "area_sqm",
    "solar_irradiance_kwh",
    "grid_distance_km",
    "slope_degrees",
    "road_distance_km",
    "elevation_m",
    "land_type",
    "region",
]


class CSVImportError(ValueError):
    """Raised when the CSV file structure or readability is invalid."""


@dataclass
class ImportReport:
    total_rows: int = 0
    imported_count: int = 0
    duplicate_count: int = 0
    rejected_count: int = 0
    errors: list[dict[str, Any]] = field(default_factory=list)
    duplicates: list[dict[str, Any]] = field(default_factory=list)
    analysis_run_id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_rows": self.total_rows,
            "imported_count": self.imported_count,
            "duplicate_count": self.duplicate_count,
            "rejected_count": self.rejected_count,
            "errors": self.errors,
            "duplicates": self.duplicates,
            "analysis_run_id": self.analysis_run_id,
        }


def _clean_text(val: Any, field_name: str, max_len: int) -> str:
    if pd.isna(val):
        raise ValueError(f"Missing required text field '{field_name}'.")
    cleaned = " ".join(str(val).strip().split())
    if not cleaned:
        raise ValueError(f"Empty value for '{field_name}'.")
    if len(cleaned) > max_len:
        raise ValueError(f"'{field_name}' exceeds max length {max_len}.")
    return cleaned


def _parse_decimal(val: Any, field_name: str, decimals: int, *, min_val: float | None = None, max_val: float | None = None) -> Decimal:
    if pd.isna(val) or isinstance(val, bool):
        raise ValueError(f"Missing or invalid numeric value for '{field_name}'.")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Non-numeric value for '{field_name}': {val!r}.") from exc
    if not math.isfinite(num):
        raise ValueError(f"Non-finite value for '{field_name}': {val!r}.")
    if min_val is not None and num < min_val:
        raise ValueError(f"'{field_name}' must be >= {min_val}, got {num}.")
    if max_val is not None and num > max_val:
        raise ValueError(f"'{field_name}' must be <= {max_val}, got {num}.")
    quant = Decimal("1." + "0" * decimals) if decimals > 0 else Decimal("1")
    return Decimal(str(num)).quantize(quant, rounding=ROUND_HALF_UP)


def _parse_int(
    val: Any,
    field_name: str,
    *,
    min_val: int | None = None,
    max_val: int | None = None,
) -> int:
    if pd.isna(val) or isinstance(val, bool):
        raise ValueError(f"Missing or invalid integer value for '{field_name}'.")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Non-integer value for '{field_name}': {val!r}.") from exc
    if not math.isfinite(num) or not num.is_integer():
        raise ValueError(f"'{field_name}' must be a whole integer, got {val!r}.")
    int_val = int(num)
    if min_val is not None and int_val < min_val:
        raise ValueError(f"'{field_name}' must be >= {min_val}, got {int_val}.")
    if max_val is not None and int_val > max_val:
        raise ValueError(f"'{field_name}' must be <= {max_val}, got {int_val}.")
    return int_val


def _sync_postgres_site_sequence() -> None:
    """Ensure PostgreSQL identity/serial sequence is >= MAX(site_id) after explicit ID inserts."""
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT setval(
                pg_get_serial_sequence('sites', 'site_id'),
                COALESCE((SELECT MAX(site_id) FROM sites), 1),
                EXISTS(SELECT 1 FROM sites)
            );
            """
        )


def import_sites_from_csv(
    source: str | Path | IO[bytes] | IO[str],
    *,
    recalculate: bool = True,
    dry_run: bool = False,
) -> ImportReport:
    """
    Validate and import solar site records from a CSV path or file-like stream.

    Prevents accidental duplicate imports by checking both `site_id` and
    `(normalized site_name, rounded latitude, rounded longitude)`.
    """
    try:
        df = pd.read_csv(source)
    except Exception as exc:
        raise CSVImportError(f"Failed to parse CSV file: {exc}") from exc

    df.columns = [str(col).strip() for col in df.columns]
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise CSVImportError(
            f"Missing required CSV column(s): {', '.join(missing_cols)}."
        )

    report = ImportReport(total_rows=len(df))
    if df.empty:
        return report

    existing_ids = set(Site.objects.values_list("site_id", flat=True))
    existing_signatures = {
        (" ".join(name.strip().split()).lower(), round(float(lat), 6), round(float(lon), 6))
        for name, lat, lon in Site.objects.values_list("site_name", "latitude", "longitude")
    }

    seen_ids_in_csv: set[int] = set()
    seen_sigs_in_csv: set[tuple[str, float, float]] = set()
    sites_to_create: list[Site] = []

    has_site_id_col = "site_id" in df.columns

    for idx, row in df.iterrows():
        line_number = int(idx) + 2  # header is line 1
        try:
            site_id: int | None = None
            if has_site_id_col and not pd.isna(row["site_id"]):
                site_id = _parse_int(row["site_id"], "site_id", min_val=1, max_val=2_000_000_000)

            site_name = _clean_text(row["site_name"], "site_name", 255)
            latitude = _parse_decimal(row["latitude"], "latitude", 7, min_val=-90.0, max_val=90.0)
            longitude = _parse_decimal(row["longitude"], "longitude", 7, min_val=-180.0, max_val=180.0)
            area_sqm = _parse_int(row["area_sqm"], "area_sqm", min_val=0, max_val=2_000_000_000)
            solar_irr = _parse_decimal(row["solar_irradiance_kwh"], "solar_irradiance_kwh", 2, min_val=0.0, max_val=99.99)
            grid_dist = _parse_decimal(row["grid_distance_km"], "grid_distance_km", 2, min_val=0.0, max_val=999.99)
            slope = _parse_decimal(row["slope_degrees"], "slope_degrees", 2, min_val=0.0, max_val=90.0)
            road_dist = _parse_decimal(row["road_distance_km"], "road_distance_km", 2, min_val=0.0, max_val=999.99)
            elevation_m = _parse_int(row["elevation_m"], "elevation_m", min_val=-500, max_val=9000)
            land_type = _clean_text(row["land_type"], "land_type", 50)
            region = _clean_text(row["region"], "region", 100)

            signature = (site_name.lower(), round(float(latitude), 6), round(float(longitude), 6))

            if (
                (site_id is not None and (site_id in existing_ids or site_id in seen_ids_in_csv))
                or signature in existing_signatures
                or signature in seen_sigs_in_csv
            ):
                report.duplicate_count += 1
                report.duplicates.append(
                    {
                        "row": line_number,
                        "site_id": site_id,
                        "site_name": site_name,
                        "reason": "Duplicate site_id or site_name/coordinates already present.",
                    }
                )
                continue

            if site_id is not None:
                seen_ids_in_csv.add(site_id)
            seen_sigs_in_csv.add(signature)

            site_kwargs: dict[str, Any] = {
                "site_name": site_name,
                "latitude": latitude,
                "longitude": longitude,
                "area_sqm": area_sqm,
                "solar_irradiance_kwh": solar_irr,
                "grid_distance_km": grid_dist,
                "slope_degrees": slope,
                "road_distance_km": road_dist,
                "elevation_m": elevation_m,
                "land_type": land_type,
                "region": region,
            }
            if site_id is not None:
                site_kwargs["site_id"] = site_id

            sites_to_create.append(Site(**site_kwargs))
        except ValueError as exc:
            report.rejected_count += 1
            report.errors.append({"row": line_number, "error": str(exc)})

    if dry_run:
        report.imported_count = len(sites_to_create)
        return report

    with transaction.atomic():
        if sites_to_create:
            Site.objects.bulk_create(sites_to_create)
            _sync_postgres_site_sequence()
            report.imported_count = len(sites_to_create)

        ensure_default_parameters()
        has_any_run = AnalysisRun.objects.exists()
        if (sites_to_create and recalculate) or (Site.objects.exists() and not has_any_run):
            is_baseline = not has_any_run
            weights = None if is_baseline else get_active_weights()
            run_name = (
                "Default Assessment Baseline"
                if is_baseline
                else "Post-Import Suitability Recalculation"
            )
            analysis_output = execute_analysis(
                weights=weights,
                name=run_name,
                preview=False,
                is_default=is_baseline,
                update_active_weights=is_baseline,
            )
            report.analysis_run_id = analysis_output["run_id"]

    return report
