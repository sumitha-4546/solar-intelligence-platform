from django.contrib import admin
from apps.analysis.models import AnalysisParameter, AnalysisResult, AnalysisRun


@admin.register(AnalysisParameter)
class AnalysisParameterAdmin(admin.ModelAdmin):
    list_display = ("param_id", "parameter_name", "weight_value", "is_active", "updated_at")


@admin.register(AnalysisRun)
class AnalysisRunAdmin(admin.ModelAdmin):
    list_display = ("run_id", "name", "is_default", "sites_analyzed", "average_score", "created_at")


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ("result_id", "site", "run", "total_suitability_score", "analysis_timestamp")
