"""Tests for automatic, idempotent startup/post-migrate CSV data initializer."""

import pytest

from apps.analysis.models import AnalysisParameter, AnalysisResult, AnalysisRun
from apps.imports.initializer import initialize_seed_data, resolve_seed_csv_path
from apps.sites.models import Site


@pytest.mark.django_db
class TestDataInitializer:
    def test_seed_csv_path_is_bundled_and_resolvable(self):
        path = resolve_seed_csv_path()
        assert path is not None
        assert path.name == "solar_sites_data.csv"

    def test_initialize_seed_data_loads_50_sites_once_and_is_idempotent(self):
        assert Site.objects.count() == 0

        first = initialize_seed_data(force=True)
        assert first["status"] == "seeded"
        assert first["imported_count"] == 50
        assert first["analysis_run_id"] is not None
        assert Site.objects.count() == 50
        assert AnalysisParameter.objects.count() == 5
        assert AnalysisRun.objects.count() == 1
        assert AnalysisResult.objects.count() == 50

        # Calling again must not duplicate sites or runs
        second = initialize_seed_data(force=True)
        assert second["status"] == "already_seeded"
        assert second["total_sites"] == 50
        assert Site.objects.count() == 50
        assert AnalysisRun.objects.count() == 1
