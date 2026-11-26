"""Django ORM models for Analysis Parameters, Runs, and Historical Results."""

from __future__ import annotations

from django.db import models
from django.db.models import Q

from apps.sites.models import Site


class AnalysisParameter(models.Model):
    """Stores configurable parameter weights for suitability scoring."""

    param_id = models.AutoField(primary_key=True)
    parameter_name = models.CharField(max_length=100, unique=True)
    weight_value = models.DecimalField(
        max_digits=6,
        decimal_places=5,
        help_text="Weight value between 0 and 1",
    )
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analysis_parameters"
        ordering = ["param_id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(weight_value__gte=0, weight_value__lte=1),
                name="chk_param_weight_range",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.parameter_name} ({self.weight_value})"


class AnalysisRun(models.Model):
    """Groups a batch of site analysis calculations under a single weight configuration."""

    run_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150)
    weights_snapshot = models.JSONField()
    is_default = models.BooleanField(default=False)
    sites_analyzed = models.IntegerField(default=0)
    average_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "analysis_runs"
        ordering = ["-created_at", "-run_id"]

    def __str__(self) -> str:
        return f"{self.name} (Run #{self.run_id})"


class AnalysisResult(models.Model):
    """Stores calculated component and total suitability scores with weight snapshots."""

    result_id = models.AutoField(primary_key=True)
    site = models.ForeignKey(
        Site,
        on_delete=models.CASCADE,
        db_column="site_id",
        related_name="analysis_results",
    )
    run = models.ForeignKey(
        AnalysisRun,
        on_delete=models.CASCADE,
        db_column="run_id",
        related_name="results",
        null=True,
        blank=True,
    )
    solar_irradiance_score = models.DecimalField(max_digits=5, decimal_places=2)
    area_score = models.DecimalField(max_digits=5, decimal_places=2)
    grid_distance_score = models.DecimalField(max_digits=5, decimal_places=2)
    slope_score = models.DecimalField(max_digits=5, decimal_places=2)
    infrastructure_score = models.DecimalField(max_digits=5, decimal_places=2)
    total_suitability_score = models.DecimalField(max_digits=5, decimal_places=2)
    analysis_timestamp = models.DateTimeField(auto_now_add=True)
    parameters_snapshot = models.JSONField(
        help_text="JSON snapshot of weights used for this analysis",
    )

    class Meta:
        db_table = "analysis_results"
        ordering = ["-analysis_timestamp", "-result_id"]
        indexes = [
            models.Index(fields=["total_suitability_score"], name="idx_results_total_score"),
            models.Index(fields=["site"], name="idx_results_site_id"),
            models.Index(fields=["run"], name="idx_results_run_id"),
            models.Index(fields=["analysis_timestamp"], name="idx_results_timestamp"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(solar_irradiance_score__gte=0, solar_irradiance_score__lte=100),
                name="chk_res_solar_score_range",
            ),
            models.CheckConstraint(
                condition=Q(area_score__gte=0, area_score__lte=100),
                name="chk_res_area_score_range",
            ),
            models.CheckConstraint(
                condition=Q(grid_distance_score__gte=0, grid_distance_score__lte=100),
                name="chk_res_grid_score_range",
            ),
            models.CheckConstraint(
                condition=Q(slope_score__gte=0, slope_score__lte=100),
                name="chk_res_slope_score_range",
            ),
            models.CheckConstraint(
                condition=Q(infrastructure_score__gte=0, infrastructure_score__lte=100),
                name="chk_res_infra_score_range",
            ),
            models.CheckConstraint(
                condition=Q(total_suitability_score__gte=0, total_suitability_score__lte=100),
                name="chk_res_total_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Site #{self.site_id} -> {self.total_suitability_score}"


class AiSiteAdvice(models.Model):
    """Caches Gemini AI Solar Site Advisor briefings tied to a Site and AnalysisRun."""

    advice_id = models.AutoField(primary_key=True)
    site = models.ForeignKey(
        Site,
        on_delete=models.CASCADE,
        db_column="site_id",
        related_name="ai_advices",
    )
    run = models.ForeignKey(
        AnalysisRun,
        on_delete=models.CASCADE,
        db_column="run_id",
        related_name="ai_advices",
        null=True,
        blank=True,
    )
    model_name = models.CharField(max_length=100)
    weights_snapshot = models.JSONField()
    advice_payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ai_site_advice"
        ordering = ["-updated_at", "-advice_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["site", "run"],
                name="uq_ai_advice_site_run",
            ),
        ]

    def __str__(self) -> str:
        return f"AI Advice Site #{self.site_id} (Run #{self.run_id})"
