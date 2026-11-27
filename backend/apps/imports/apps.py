from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _run_post_migrate_seed(sender, **kwargs):
    if getattr(sender, "label", None) != "analysis":
        return
    from apps.imports.initializer import initialize_seed_data

    initialize_seed_data()


class ImportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.imports"
    verbose_name = "Dataset Imports"

    def ready(self) -> None:
        post_migrate.connect(
            _run_post_migrate_seed,
            dispatch_uid="solar_intelligence_post_migrate_seed",
        )
