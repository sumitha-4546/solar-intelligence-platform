"""
Automatic, idempotent startup & post-migrate data initializer.

Ensures that on any fresh environment (local dev, Docker, or new deployment),
the 50 baseline solar sites, 5 default MCDA parameters, and initial AnalysisRun
are automatically seeded if the `sites` table is empty.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from django.conf import settings
from django.db import OperationalError, ProgrammingError, connection

logger = logging.getLogger(__name__)

_init_lock = threading.Lock()
_initialized_in_process = False


def resolve_seed_csv_path() -> Path | None:
    """Locate solar_sites_data.csv across local repo and Docker layouts."""
    configured = getattr(settings, "SEED_CSV_PATH", None)
    candidates: list[Path] = []
    if configured:
        candidates.append(Path(configured))
    base_dir = Path(settings.BASE_DIR)
    candidates.extend(
        [
            base_dir / "seed_data" / "solar_sites_data.csv",
            base_dir.parent / "database" / "seed" / "solar_sites_data.csv",
            Path("/seed/solar_sites_data.csv"),
        ]
    )
    for path in candidates:
        if path.exists() and path.is_file():
            return path
    return None


def initialize_seed_data(*, force: bool = False) -> dict[str, object]:
    """
    Seed initial CSV dataset and baseline analysis if the database has zero sites.

    Safe to invoke multiple times; skips immediately when sites already exist.
    Disabled automatically during automated test runs unless `force=True`.
    """
    global _initialized_in_process

    if not force and not getattr(settings, "AUTO_SEED_DATA", True):
        return {"status": "skipped", "reason": "auto_seed_disabled"}

    if not force and _initialized_in_process:
        return {"status": "skipped", "reason": "already_checked_in_process"}

    with _init_lock:
        if not force and _initialized_in_process:
            return {"status": "skipped", "reason": "already_checked_in_process"}

        from apps.analysis.models import AnalysisRun
        from apps.analysis.service import ensure_default_parameters, execute_analysis
        from apps.imports.services import import_sites_from_csv
        from apps.sites.models import Site

        try:
            tables = set(connection.introspection.table_names())
            if "sites" not in tables or "analysis_parameters" not in tables:
                return {"status": "skipped", "reason": "migrations_not_applied"}

            ensure_default_parameters()

            if Site.objects.exists():
                if not AnalysisRun.objects.exists():
                    execute_analysis(
                        weights=None,
                        name="Default Assessment Baseline",
                        preview=False,
                        is_default=True,
                        update_active_weights=True,
                    )
                _initialized_in_process = True
                return {"status": "already_seeded", "total_sites": Site.objects.count()}

            csv_path = resolve_seed_csv_path()
            if csv_path is None:
                logger.warning("Seed CSV solar_sites_data.csv not found; skipping auto-initialization.")
                return {"status": "skipped", "reason": "seed_csv_missing"}

            report = import_sites_from_csv(csv_path, recalculate=True, dry_run=False)
            _initialized_in_process = True
            logger.info(
                "Auto-initialized Solar Intelligence dataset from %s: imported=%s, run_id=%s",
                csv_path,
                report.imported_count,
                report.analysis_run_id,
            )
            return {
                "status": "seeded",
                "imported_count": report.imported_count,
                "analysis_run_id": report.analysis_run_id,
            }
        except (OperationalError, ProgrammingError) as exc:
            logger.warning("Database not ready for auto-seeding yet: %s", exc)
            return {"status": "skipped", "reason": "database_unavailable"}
