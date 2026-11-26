"""API URL routing for Solar Intelligence Platform."""

from django.urls import path

from apps.analytics.views import (
    AnalysisHistoryDetailView,
    AnalysisHistoryListView,
    AnalyzeView,
    ConfigurationWeightsView,
    DataImportView,
    ExportView,
    HealthCheckView,
    SiteAiAdvisorView,
    SiteDetailView,
    SiteListView,
    SiteMapView,
    SiteTopRankedView,
    StatisticsView,
)

urlpatterns = [
    path("health", HealthCheckView.as_view(), name="api-health"),
    path("sites", SiteListView.as_view(), name="api-sites-list"),
    path("sites/map", SiteMapView.as_view(), name="api-sites-map"),
    path("sites/top-ranked", SiteTopRankedView.as_view(), name="api-sites-top-ranked"),
    path("sites/<int:site_id>", SiteDetailView.as_view(), name="api-site-detail"),
    path("sites/<int:site_id>/ai-advisor", SiteAiAdvisorView.as_view(), name="api-site-ai-advisor"),
    path("analyze", AnalyzeView.as_view(), name="api-analyze"),
    path("analysis/history", AnalysisHistoryListView.as_view(), name="api-analysis-history"),
    path("analysis/history/<int:run_id>", AnalysisHistoryDetailView.as_view(), name="api-analysis-history-detail"),
    path("configuration/weights", ConfigurationWeightsView.as_view(), name="api-configuration-weights"),
    path("statistics", StatisticsView.as_view(), name="api-statistics"),
    path("export", ExportView.as_view(), name="api-export"),
    path("data/import", DataImportView.as_view(), name="api-data-import"),
]
