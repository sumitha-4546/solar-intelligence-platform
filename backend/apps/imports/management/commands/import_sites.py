"""Management command: python manage.py import_sites <csv_path>"""

from __future__ import annotations

from pathlib import Path
from django.core.management.base import BaseCommand, CommandError

from apps.imports.services import CSVImportError, import_sites_from_csv


class Command(BaseCommand):
    help = "Validate and import solar site records from a CSV dataset idempotently."

    def add_arguments(self, parser) -> None:
        parser.add_argument("csv_path", type=str, help="Path to the CSV file (e.g., solar_sites_data.csv).")
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate CSV rows without committing to the database.",
        )
        parser.add_argument(
            "--no-recalculate",
            action="store_true",
            help="Skip recalculating suitability scores after import.",
        )

    def handle(self, *args, **options) -> None:
        csv_path = Path(options["csv_path"])
        if not csv_path.exists() or not csv_path.is_file():
            raise CommandError(f"CSV file not found: {csv_path}")

        try:
            report = import_sites_from_csv(
                csv_path,
                recalculate=not options["no_recalculate"],
                dry_run=options["dry_run"],
            )
        except CSVImportError as exc:
            raise CommandError(str(exc)) from exc

        mode = "[DRY RUN] " if options["dry_run"] else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"{mode}CSV Import Summary for {csv_path.name}: "
                f"total={report.total_rows}, imported={report.imported_count}, "
                f"duplicates_skipped={report.duplicate_count}, rejected={report.rejected_count}"
            )
        )
        if report.analysis_run_id is not None:
            self.stdout.write(f"Suitability scores computed in AnalysisRun #{report.analysis_run_id}.")

        for err in report.errors[:10]:
            self.stderr.write(self.style.WARNING(f"  Row {err['row']}: {err['error']}"))
        for dup in report.duplicates[:10]:
            self.stdout.write(f"  Skipped duplicate row {dup['row']}: {dup['site_name']}")
