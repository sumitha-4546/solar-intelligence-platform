import axios from "axios";
import type {
  AiAdvisorResponse,
  AnalysisRunSummary,
  AnalyzeResponse,
  ImportReportResponse,
  ScoringWeights,
  SiteDetailResponse,
  SiteFilterParams,
  SiteRecord,
  StatisticsResponse,
} from "@/types/solar";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

function cleanParams(params: Record<string, unknown>): Record<string, unknown> {
  const cleaned: Record<string, unknown> = {};
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== "") {
      cleaned[key] = val;
    }
  }
  return cleaned;
}

export const solarApi = {
  async getHealth() {
    const { data } = await apiClient.get<{
      status: string;
      total_sites: number;
      total_analysis_runs: number;
      latest_run_id: number | null;
      spatial: { database_vendor: string; mysql_spatial_enabled?: boolean; spatial_mode: string };
    }>("/health");
    return data;
  },

  async getSites(params: SiteFilterParams = {}) {
    const { data } = await apiClient.get<{
      count: number;
      total_count: number;
      limit: number;
      offset: number;
      run_id: number | null;
      run_name: string;
      weights: ScoringWeights;
      results: SiteRecord[];
    }>("/sites", { params: cleanParams(params as Record<string, unknown>) });
    return data;
  },

  async getMapSites(params: SiteFilterParams = {}) {
    const { data } = await apiClient.get<{
      count: number;
      run_id: number | null;
      weights: ScoringWeights;
      spatial: { database_vendor: string; mysql_spatial_enabled?: boolean; spatial_mode: string };
      bounds: [[number, number], [number, number]] | null;
      sites: SiteRecord[];
      geojson: { type: "FeatureCollection"; features: unknown[] };
    }>("/sites/map", { params: cleanParams(params as Record<string, unknown>) });
    return data;
  },

  async getTopRanked(limit = 10, runId?: number | null) {
    const { data } = await apiClient.get<{
      count: number;
      run_id: number | null;
      weights: ScoringWeights;
      results: SiteRecord[];
    }>("/sites/top-ranked", { params: cleanParams({ limit, run_id: runId }) });
    return data;
  },

  async getSiteDetail(siteId: number, runId?: number | null) {
    const { data } = await apiClient.get<SiteDetailResponse>(`/sites/${siteId}`, {
      params: cleanParams({ run_id: runId }),
    });
    return data;
  },

  async getStatistics(params: SiteFilterParams = {}) {
    const { data } = await apiClient.get<StatisticsResponse>("/statistics", {
      params: cleanParams(params as Record<string, unknown>),
    });
    return data;
  },

  async getWeightsConfig() {
    const { data } = await apiClient.get<{
      active_weights: ScoringWeights;
      default_weights: ScoringWeights;
      parameters: Array<{
        param_id: number;
        parameter_name: string;
        weight_value: number;
        description: string;
        is_active: boolean;
        updated_at: string;
      }>;
    }>("/configuration/weights");
    return data;
  },

  async analyze(payload: {
    weights: ScoringWeights;
    name?: string;
    preview?: boolean;
    update_active_weights?: boolean;
  }) {
    const { data } = await apiClient.post<AnalyzeResponse>("/analyze", payload);
    return data;
  },

  async getAnalysisHistory() {
    const { data } = await apiClient.get<{
      count: number;
      results: AnalysisRunSummary[];
    }>("/analysis/history");
    return data;
  },

  async getAnalysisHistoryDetail(runId: number) {
    const { data } = await apiClient.get<AnalysisRunSummary & { rankings: SiteRecord[] }>(
      `/analysis/history/${runId}`
    );
    return data;
  },

  getExportUrl(format: "csv" | "json", params: SiteFilterParams = {}) {
    const search = new URLSearchParams();
    search.set("format", format);
    const cleaned = cleanParams(params as Record<string, unknown>);
    for (const [k, v] of Object.entries(cleaned)) {
      search.set(k, String(v));
    }
    return `${API_BASE_URL}/export?${search.toString()}`;
  },

  async importCsv(file: File, recalculate = true) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("recalculate", recalculate ? "true" : "false");
    const { data } = await apiClient.post<ImportReportResponse>("/data/import", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async getAiAdvisor(siteId: number, runId?: number | null) {
    const { data } = await apiClient.get<AiAdvisorResponse>(`/sites/${siteId}/ai-advisor`, {
      params: cleanParams({ run_id: runId }),
    });
    return data;
  },

  async generateAiAdvisor(siteId: number, options: { runId?: number | null; refresh?: boolean } = {}) {
    const { data } = await apiClient.post<AiAdvisorResponse>(
      `/sites/${siteId}/ai-advisor`,
      {
        run_id: options.runId ?? undefined,
        refresh: Boolean(options.refresh),
      },
      { timeout: 45000 }
    );
    return data;
  },
};
