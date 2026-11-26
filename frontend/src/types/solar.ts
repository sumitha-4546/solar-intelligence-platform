export type SuitabilityCategory = "Excellent" | "Good" | "Moderate" | "Poor" | "Very Poor";

export interface ScoringWeights {
  solar: number;
  area: number;
  grid: number;
  slope: number;
  infrastructure: number;
}

export interface SiteRecord {
  site_id: number;
  site_name: string;
  latitude: number;
  longitude: number;
  area_sqm: number;
  estimated_capacity_mw: number;
  solar_irradiance_kwh: number;
  grid_distance_km: number;
  slope_degrees: number;
  road_distance_km: number;
  elevation_m: number;
  land_type: string;
  region: string;
  solar_irradiance_score: number;
  area_score: number;
  grid_distance_score: number;
  slope_score: number;
  infrastructure_score: number;
  total_suitability_score: number;
  category: SuitabilityCategory;
  category_color: string;
  category_hex: string;
  rank: number;
  analysis_timestamp?: string | null;
  distance_from_center_km?: number;
}

export interface ExplainableComponent {
  key: keyof ScoringWeights;
  label: string;
  raw_value: number;
  unit: string;
  score: number;
  weight: number;
  weighted_contribution: number;
  rating: string;
  explanation: string;
}

export interface SiteDetailResponse {
  site: {
    site_id: number;
    site_name: string;
    latitude: number;
    longitude: number;
    area_sqm: number;
    estimated_capacity_mw: number;
    solar_irradiance_kwh: number;
    grid_distance_km: number;
    slope_degrees: number;
    road_distance_km: number;
    elevation_m: number;
    land_type: string;
    region: string;
    created_at: string;
    updated_at: string;
  };
  analysis: {
    run_id: number | null;
    run_name: string;
    rank: number | null;
    total_sites: number;
    solar_irradiance_score: number;
    area_score: number;
    grid_distance_score: number;
    slope_score: number;
    infrastructure_score: number;
    total_suitability_score: number;
    category: SuitabilityCategory;
    category_color: string;
    category_hex: string;
    recommendation: string;
    weights_used: ScoringWeights;
    weighted_contributions: Record<keyof ScoringWeights, number>;
  };
  explainability: {
    estimated_capacity_mw: number;
    components: ExplainableComponent[];
    strengths: string[];
    limitations: string[];
    improvement_opportunities: string[];
  };
  nearby_sites: Array<{
    site_id: number;
    site_name: string;
    distance_km: number;
    total_suitability_score: number;
    category: SuitabilityCategory;
    category_hex: string;
    latitude: number;
    longitude: number;
  }>;
  history: Array<{
    result_id: number;
    run_id: number | null;
    run_name: string;
    total_suitability_score: number;
    solar_irradiance_score: number;
    area_score: number;
    grid_distance_score: number;
    slope_score: number;
    infrastructure_score: number;
    weights_snapshot: ScoringWeights;
    analysis_timestamp: string;
  }>;
}

export interface StatisticsResponse {
  run_id: number | null;
  run_name: string;
  weights: ScoringWeights;
  kpis: {
    total_sites: number;
    average_score: number;
    min_score: number;
    max_score: number;
    excellent_sites: number;
    good_sites: number;
    moderate_sites: number;
    poor_sites: number;
    very_poor_sites: number;
    recommended_land_area_sqm: number;
    total_land_area_sqm: number;
    recommended_capacity_mw: number;
    highest_scoring_site: {
      site_id: number;
      site_name: string;
      total_suitability_score: number;
      region: string;
      land_type: string;
    } | null;
  };
  score_distribution: Array<{ label: string; count: number; color: string }>;
  category_distribution: Array<{
    category: SuitabilityCategory;
    count: number;
    percentage: number;
    color: string;
  }>;
  top_sites: SiteRecord[];
  bottom_sites: SiteRecord[];
  regional_distribution: Array<{
    region: string;
    site_count: number;
    avg_score: number;
    max_score: number;
    min_score: number;
    total_area_sqm: number;
    avg_irradiance_kwh: number;
  }>;
  land_type_distribution: Array<{
    land_type: string;
    site_count: number;
    avg_score: number;
    max_score: number;
    total_area_sqm: number;
  }>;
  parameter_averages: {
    solar_irradiance_score: number;
    area_score: number;
    grid_distance_score: number;
    slope_score: number;
    infrastructure_score: number;
    raw_solar_irradiance_kwh: number;
    raw_area_sqm: number;
    raw_grid_distance_km: number;
    raw_slope_degrees: number;
    raw_road_distance_km: number;
  };
  irradiance_comparison: Array<{
    site_id: number;
    site_name: string;
    solar_irradiance_kwh: number;
    solar_irradiance_score: number;
    total_suitability_score: number;
    land_type: string;
  }>;
  recent_activity: AnalysisRunSummary[];
  filter_options: {
    regions: string[];
    land_types: string[];
  };
}

export interface AnalysisRunSummary {
  run_id: number;
  name: string;
  is_default: boolean;
  sites_analyzed: number;
  average_score: number;
  weights_snapshot: ScoringWeights;
  created_at: string;
}

export interface AnalyzeRankingRow {
  site_id: number;
  site_name: string;
  region: string;
  land_type: string;
  rank: number;
  baseline_rank: number;
  rank_change_vs_baseline: number;
  previous_rank: number;
  rank_change_vs_previous: number;
  total_suitability_score: number;
  baseline_score: number;
  score_change_vs_baseline: number;
  score_change_vs_previous: number;
  category: SuitabilityCategory;
  category_color: string;
  solar_irradiance_score: number;
  area_score: number;
  grid_distance_score: number;
  slope_score: number;
  infrastructure_score: number;
}

export interface AnalyzeResponse {
  preview: boolean;
  run_id: number | null;
  name: string;
  created_at: string | null;
  weights: ScoringWeights;
  sites_analyzed: number;
  average_score: number;
  baseline_average_score: number;
  rankings: AnalyzeRankingRow[];
}

export interface SiteFilterParams {
  search?: string;
  region?: string;
  land_type?: string;
  category?: string;
  min_score?: number | null;
  max_score?: number | null;
  sort_by?: string;
  order?: "asc" | "desc";
  limit?: number;
  offset?: number;
  run_id?: number | null;
  lat?: number | null;
  lng?: number | null;
  radius_km?: number | null;
}

export interface ImportReportResponse {
  message: string;
  total_rows: number;
  imported_count: number;
  duplicate_count: number;
  rejected_count: number;
  errors: Array<{ row: number; error: string }>;
  duplicates: Array<{ row: number; site_id: number | null; site_name: string; reason: string }>;
  analysis_run_id: number | null;
}

export interface AiAdvisorPayload {
  natural_language_explanation: string;
  strengths: string[];
  weaknesses_and_limitations: string[];
  improvement_recommendations: string[];
  infrastructure_recommendations: string[];
  investment_readiness: {
    status: "High Readiness" | "Conditional Readiness" | "Needs Mitigation" | "Not Recommended";
    summary: string;
    key_next_steps: string[];
  };
}

export interface AiAdvisorResponse {
  site_id: number;
  run_id: number | null;
  model?: string;
  cached: boolean;
  scores_locked: boolean;
  deterministic_score: number;
  deterministic_category: SuitabilityCategory;
  generated_at?: string;
  advice: AiAdvisorPayload | null;
}
