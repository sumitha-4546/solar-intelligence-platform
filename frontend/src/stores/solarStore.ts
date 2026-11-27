import { defineStore } from "pinia";
import { ref } from "vue";
import { solarApi } from "@/services/api";
import type { AnalysisRunSummary, ScoringWeights, SiteRecord } from "@/types/solar";

export const useSolarStore = defineStore("solar", () => {
  const activeRunId = ref<number | null>(null);
  const activeWeights = ref<ScoringWeights>({
    solar: 0.35,
    area: 0.25,
    grid: 0.2,
    slope: 0.15,
    infrastructure: 0.05,
  });
  const defaultWeights = ref<ScoringWeights>({
    solar: 0.35,
    area: 0.25,
    grid: 0.2,
    slope: 0.15,
    infrastructure: 0.05,
  });
  const historyRuns = ref<AnalysisRunSummary[]>([]);
  const compareSiteIds = ref<number[]>([9, 4, 16]);
  const darkMode = ref<boolean>(false);
  const allSitesCache = ref<SiteRecord[]>([]);
  const spatialMode = ref<string>("mysql_spatial_st_distance_sphere");

  async function refreshGlobalState() {
    try {
      const [config, history, health] = await Promise.all([
        solarApi.getWeightsConfig(),
        solarApi.getAnalysisHistory(),
        solarApi.getHealth(),
      ]);
      activeWeights.value = config.active_weights;
      defaultWeights.value = config.default_weights;
      historyRuns.value = history.results;
      spatialMode.value = health.spatial.spatial_mode;
      if (activeRunId.value === null && history.results.length > 0) {
        activeRunId.value = history.results[0].run_id;
      }
    } catch {
      // Components display localized error state when API is unreachable
    }
  }

  function toggleDarkMode() {
    darkMode.value = !darkMode.value;
    document.documentElement.classList.toggle("dark", darkMode.value);
  }

  function toggleCompareSite(siteId: number) {
    const idx = compareSiteIds.value.indexOf(siteId);
    if (idx >= 0) {
      if (compareSiteIds.value.length > 2) {
        compareSiteIds.value.splice(idx, 1);
      }
      return;
    }
    if (compareSiteIds.value.length < 4) {
      compareSiteIds.value.push(siteId);
    }
  }

  function setActiveRun(runId: number | null) {
    activeRunId.value = runId;
  }

  return {
    activeRunId,
    activeWeights,
    defaultWeights,
    historyRuns,
    compareSiteIds,
    darkMode,
    allSitesCache,
    spatialMode,
    refreshGlobalState,
    toggleDarkMode,
    toggleCompareSite,
    setActiveRun,
  };
});
