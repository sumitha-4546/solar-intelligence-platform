import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";
import ScoreBadge from "@/components/ScoreBadge.vue";
import KpiCard from "@/components/KpiCard.vue";
import OverviewDashboard from "@/views/OverviewDashboard.vue";
import GeospatialExplorer from "@/views/GeospatialExplorer.vue";
import SiteAnalysisDetail from "@/views/SiteAnalysisDetail.vue";
import ScoringConfiguration from "@/views/ScoringConfiguration.vue";
import { solarApi } from "@/services/api";
import { Sun } from "lucide-vue-next";

vi.mock("leaflet", () => {
  const layerMock: Record<string, any> = {
    addTo: () => layerMock,
    remove: () => layerMock,
    addLayer: () => layerMock,
    bindPopup: () => layerMock,
    on: () => layerMock,
    openPopup: () => layerMock,
  };
  const mapMock: Record<string, any> = {
    removeLayer: () => mapMock,
    fitBounds: () => mapMock,
    hasLayer: () => false,
    setView: () => mapMock,
    remove: () => undefined,
  };
  return {
    default: {
      map: () => mapMock,
      tileLayer: () => layerMock,
      layerGroup: () => layerMock,
      markerClusterGroup: () => layerMock,
      marker: () => layerMock,
      circleMarker: () => layerMock,
      divIcon: () => ({}),
      latLngBounds: () => ({}),
    },
  };
});
vi.mock("leaflet.markercluster", () => ({}));

vi.mock("vue-chartjs", () => ({
  Bar: { template: "<div class='mock-bar-chart' />", props: ["data", "options"] },
  Doughnut: { template: "<div class='mock-doughnut-chart' />", props: ["data", "options"] },
  Radar: { template: "<div class='mock-radar-chart' />", props: ["data", "options"] },
}));

function makeTestRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", component: OverviewDashboard },
      { path: "/explorer", component: { template: "<div />" } },
      { path: "/scoring", component: ScoringConfiguration },
      { path: "/analytics", component: { template: "<div />" } },
      { path: "/sites/:id", component: { template: "<div />" } },
    ],
  });
}

describe("Solar Intelligence UI Components & Views", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.restoreAllMocks();
  });

  it("renders ScoreBadge with category and formatted score", () => {
    const wrapper = mount(ScoreBadge, {
      props: { category: "Excellent", score: 94.56 },
    });
    expect(wrapper.text()).toContain("Excellent");
    expect(wrapper.text()).toContain("94.6");
  });

  it("renders KpiCard with title, value, and subtitle", () => {
    const wrapper = mount(KpiCard, {
      props: { title: "Total Solar Sites", value: 50, subtitle: "1 active region", icon: Sun },
    });
    expect(wrapper.text()).toContain("Total Solar Sites");
    expect(wrapper.text()).toContain("50");
  });

  it("renders OverviewDashboard using backend statistics data", async () => {
    vi.spyOn(solarApi, "getStatistics").mockResolvedValue({
      run_id: 1,
      run_name: "Default Assessment Baseline",
      weights: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
      kpis: {
        total_sites: 50,
        average_score: 86.2,
        min_score: 34.1,
        max_score: 100.0,
        excellent_sites: 35,
        good_sites: 10,
        moderate_sites: 4,
        poor_sites: 1,
        very_poor_sites: 0,
        recommended_land_area_sqm: 2100000,
        total_land_area_sqm: 2250000,
        recommended_capacity_mw: 210,
        highest_scoring_site: {
          site_id: 9,
          site_name: "Sulur Airbase Adjacent",
          total_suitability_score: 100,
          region: "Tamil Nadu",
          land_type: "Open Land",
        },
      },
      score_distribution: [{ label: "80-100 (Excellent)", count: 35, color: "#10b981" }],
      category_distribution: [{ category: "Excellent", count: 35, percentage: 70, color: "#10b981" }],
      top_sites: [
        {
          site_id: 9,
          site_name: "Sulur Airbase Adjacent",
          latitude: 11.0244,
          longitude: 77.1686,
          area_sqm: 95000,
          estimated_capacity_mw: 9.5,
          solar_irradiance_kwh: 6.2,
          grid_distance_km: 0.5,
          slope_degrees: 0.8,
          road_distance_km: 0.2,
          elevation_m: 405,
          land_type: "Open Land",
          region: "Tamil Nadu",
          solar_irradiance_score: 100,
          area_score: 100,
          grid_distance_score: 100,
          slope_score: 100,
          infrastructure_score: 100,
          total_suitability_score: 100,
          category: "Excellent",
          category_color: "green",
          category_hex: "#10b981",
          rank: 1,
        },
      ],
      bottom_sites: [],
      regional_distribution: [
        {
          region: "Tamil Nadu",
          site_count: 50,
          avg_score: 86.2,
          max_score: 100,
          min_score: 34.1,
          total_area_sqm: 2250000,
          avg_irradiance_kwh: 5.65,
        },
      ],
      land_type_distribution: [],
      parameter_averages: {
        solar_irradiance_score: 94,
        area_score: 84,
        grid_distance_score: 86,
        slope_score: 92,
        infrastructure_score: 82,
        raw_solar_irradiance_kwh: 5.65,
        raw_area_sqm: 45000,
        raw_grid_distance_km: 3.5,
        raw_slope_degrees: 3.8,
        raw_road_distance_km: 1.2,
      },
      irradiance_comparison: [],
      recent_activity: [],
      filter_options: { regions: ["Tamil Nadu"], land_types: ["Open Land"] },
    });

    const router = makeTestRouter();
    await router.push("/");
    await router.isReady();

    const wrapper = mount(OverviewDashboard, {
      global: { plugins: [router] },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("50");
    expect(wrapper.text()).toContain("Sulur Airbase Adjacent");
    expect(wrapper.text()).toContain("86.20 / 100");
  });

  it("validates custom weights total and triggers preview in ScoringConfiguration", async () => {
    vi.spyOn(solarApi, "getWeightsConfig").mockResolvedValue({
      active_weights: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
      default_weights: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
      parameters: [],
    });
    vi.spyOn(solarApi, "getAnalysisHistory").mockResolvedValue({ count: 0, results: [] });
    vi.spyOn(solarApi, "getHealth").mockResolvedValue({
      status: "healthy",
      total_sites: 50,
      total_analysis_runs: 1,
      latest_run_id: 1,
      spatial: { database_vendor: "mysql", mysql_spatial_enabled: true, spatial_mode: "mysql_spatial_st_distance_sphere" },
    });
    const analyzeSpy = vi.spyOn(solarApi, "analyze").mockResolvedValue({
      preview: true,
      run_id: null,
      name: "Preview",
      created_at: null,
      weights: { solar: 0.5, area: 0.2, grid: 0.15, slope: 0.1, infrastructure: 0.05 },
      sites_analyzed: 50,
      average_score: 88.5,
      baseline_average_score: 86.2,
      rankings: [],
    });

    const router = makeTestRouter();
    const wrapper = mount(ScoringConfiguration, {
      global: { plugins: [router] },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("Total: 100%");
    expect(analyzeSpy).toHaveBeenCalled();

    const solarFirstBtn = wrapper.findAll("button").find((b) => b.text().includes("Solar First"));
    await solarFirstBtn?.trigger("click");
    await flushPromises();

    expect(analyzeSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        preview: true,
        weights: { solar: 0.5, area: 0.2, grid: 0.15, slope: 0.1, infrastructure: 0.05 },
      })
    );
  });

  it("loads GeospatialExplorer markers and applies filters", async () => {
    vi.spyOn(solarApi, "getStatistics").mockResolvedValue({
      run_id: 1,
      run_name: "Baseline",
      weights: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
      kpis: {
        total_sites: 1, average_score: 100, min_score: 100, max_score: 100,
        excellent_sites: 1, good_sites: 0, moderate_sites: 0, poor_sites: 0, very_poor_sites: 0,
        recommended_land_area_sqm: 95000, total_land_area_sqm: 95000, recommended_capacity_mw: 9.5,
        highest_scoring_site: null,
      },
      score_distribution: [], category_distribution: [], top_sites: [], bottom_sites: [],
      regional_distribution: [], land_type_distribution: [],
      parameter_averages: {
        solar_irradiance_score: 100, area_score: 100, grid_distance_score: 100, slope_score: 100, infrastructure_score: 100,
        raw_solar_irradiance_kwh: 6.2, raw_area_sqm: 95000, raw_grid_distance_km: 0.5, raw_slope_degrees: 0.8, raw_road_distance_km: 0.2,
      },
      irradiance_comparison: [], recent_activity: [],
      filter_options: { regions: ["Tamil Nadu"], land_types: ["Open Land"] },
    });
    const mapSpy = vi.spyOn(solarApi, "getMapSites").mockResolvedValue({
      count: 1,
      run_id: 1,
      weights: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
      spatial: { database_vendor: "mysql", mysql_spatial_enabled: true, spatial_mode: "mysql_spatial_st_distance_sphere" },
      bounds: [[11.0, 77.1], [11.1, 77.2]],
      sites: [
        {
          site_id: 9, site_name: "Sulur Airbase Adjacent", latitude: 11.0244, longitude: 77.1686,
          area_sqm: 95000, estimated_capacity_mw: 9.5, solar_irradiance_kwh: 6.2,
          grid_distance_km: 0.5, slope_degrees: 0.8, road_distance_km: 0.2, elevation_m: 405,
          land_type: "Open Land", region: "Tamil Nadu",
          solar_irradiance_score: 100, area_score: 100, grid_distance_score: 100,
          slope_score: 100, infrastructure_score: 100, total_suitability_score: 100,
          category: "Excellent", category_color: "green", category_hex: "#10b981", rank: 1,
        },
      ],
      geojson: { type: "FeatureCollection", features: [] },
    });

    const router = makeTestRouter();
    const wrapper = mount(GeospatialExplorer, { global: { plugins: [router] } });
    await flushPromises();

    expect(mapSpy).toHaveBeenCalled();
    expect(wrapper.text()).toContain("Sulur Airbase Adjacent");
    expect(wrapper.text()).toContain("100.0");
  });

  it("renders SiteAnalysisDetail breakdown for a specific site", async () => {
    vi.spyOn(solarApi, "getSiteDetail").mockResolvedValue({
      site: {
        site_id: 9, site_name: "Sulur Airbase Adjacent", latitude: 11.0244, longitude: 77.1686,
        area_sqm: 95000, estimated_capacity_mw: 9.5, solar_irradiance_kwh: 6.2,
        grid_distance_km: 0.5, slope_degrees: 0.8, road_distance_km: 0.2, elevation_m: 405,
        land_type: "Open Land", region: "Tamil Nadu", created_at: "", updated_at: "",
      },
      analysis: {
        run_id: 1, run_name: "Baseline", rank: 1, total_sites: 50,
        solar_irradiance_score: 100, area_score: 100, grid_distance_score: 100,
        slope_score: 100, infrastructure_score: 100, total_suitability_score: 100,
        category: "Excellent", category_color: "green", category_hex: "#10b981",
        recommendation: "Prioritize for immediate solar development.",
        weights_used: { solar: 0.35, area: 0.25, grid: 0.2, slope: 0.15, infrastructure: 0.05 },
        weighted_contributions: { solar: 35, area: 25, grid: 20, slope: 15, infrastructure: 5 },
      },
      explainability: {
        estimated_capacity_mw: 9.5,
        components: [
          {
            key: "solar", label: "Solar Irradiance", raw_value: 6.2, unit: "kWh/m²/day",
            score: 100, weight: 0.35, weighted_contribution: 35, rating: "Optimal",
            explanation: "Strong solar potential: the site receives 6.20 kWh/m²/day.",
          },
        ],
        strengths: ["Solar Irradiance (100.00/100)"],
        limitations: ["No major technical parameter penalties detected."],
        improvement_opportunities: ["Proceed directly to geotechnical bore testing."],
      },
      nearby_sites: [],
      history: [],
    });
    vi.spyOn(solarApi, "getAiAdvisor").mockResolvedValue({
      site_id: 9,
      run_id: 1,
      cached: false,
      scores_locked: true,
      deterministic_score: 100,
      deterministic_category: "Excellent",
      advice: null,
    });
    const genAdvisorSpy = vi.spyOn(solarApi, "generateAiAdvisor").mockResolvedValue({
      site_id: 9,
      run_id: 1,
      model: "gemini-2.5-flash",
      cached: false,
      scores_locked: true,
      deterministic_score: 100,
      deterministic_category: "Excellent",
      advice: {
        natural_language_explanation: "Gemini summary confirming 100.00 deterministic score.",
        strengths: ["Strong 6.2 kWh/m²/day irradiance."],
        weaknesses_and_limitations: ["None identified in survey metrics."],
        improvement_recommendations: ["Proceed to PVsyst modeling."],
        infrastructure_recommendations: ["Tie directly to 0.5 km grid."],
        investment_readiness: {
          status: "High Readiness",
          summary: "Ready for permitting.",
          key_next_steps: ["Confirm bay availability.", "Geotechnical study."],
        },
      },
    });

    const router = makeTestRouter();
    await router.push("/sites/9");
    await router.isReady();

    const wrapper = mount(SiteAnalysisDetail, { global: { plugins: [router] } });
    await flushPromises();

    expect(wrapper.text()).toContain("Sulur Airbase Adjacent");
    expect(wrapper.text()).toContain("Strong solar potential");
    expect(wrapper.text()).toContain("9.5 MW");
    expect(wrapper.text()).toContain("AI Solar Site Advisor");

    const aiBtn = wrapper.findAll("button").find((b) => b.text().includes("Generate AI Advisor Brief"));
    await aiBtn?.trigger("click");
    await flushPromises();

    expect(genAdvisorSpy).toHaveBeenCalledWith(9, { runId: 1, refresh: false });
    expect(wrapper.text()).toContain("High Readiness");
    expect(wrapper.text()).toContain("Gemini summary confirming 100.00 deterministic score.");
  });
});
