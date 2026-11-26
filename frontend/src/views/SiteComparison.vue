<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import { Award, Check, X } from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import BarChart from "@/components/charts/BarChart.vue";
import ChartCard from "@/components/charts/ChartCard.vue";
import RadarChart from "@/components/charts/RadarChart.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { SiteRecord } from "@/types/solar";

const store = useSolarStore();
const allSites = ref<SiteRecord[]>([]);
const loading = ref(true);
const search = ref("");

async function loadAllSites() {
  loading.value = true;
  try {
    const res = await solarApi.getSites({ limit: 500, sort_by: "rank", order: "asc", run_id: store.activeRunId });
    allSites.value = res.results;
  } finally {
    loading.value = false;
  }
}

onMounted(loadAllSites);
watch(() => store.activeRunId, loadAllSites);

const selectedSites = computed(() => {
  const byId = new Map(allSites.value.map((s) => [s.site_id, s]));
  return store.compareSiteIds
    .map((id) => byId.get(id))
    .filter((s): s is SiteRecord => Boolean(s))
    .sort((a, b) => b.total_suitability_score - a.total_suitability_score);
});

const winnerId = computed(() => selectedSites.value[0]?.site_id ?? null);

const filteredPickerSites = computed(() => {
  const q = search.value.trim().toLowerCase();
  if (!q) return allSites.value;
  return allSites.value.filter(
    (s) => s.site_name.toLowerCase().includes(q) || s.land_type.toLowerCase().includes(q)
  );
});

const palette = [
  { border: "#10b981", bg: "rgba(16, 185, 129, 0.2)" },
  { border: "#3b82f6", bg: "rgba(59, 130, 246, 0.2)" },
  { border: "#f59e0b", bg: "rgba(245, 158, 11, 0.2)" },
  { border: "#8b5cf6", bg: "rgba(139, 92, 246, 0.2)" },
];

const radarChartData = computed(() => ({
  labels: ["Solar Irradiance", "Land Area", "Grid Proximity", "Terrain Slope", "Road Infra"],
  datasets: selectedSites.value.map((s, idx) => ({
    label: s.site_name,
    data: [
      s.solar_irradiance_score,
      s.area_score,
      s.grid_distance_score,
      s.slope_score,
      s.infrastructure_score,
    ],
    borderColor: palette[idx % palette.length].border,
    backgroundColor: palette[idx % palette.length].bg,
  })),
}));

const groupedBarData = computed(() => ({
  labels: ["Overall Score", "Solar", "Area", "Grid", "Slope", "Infrastructure"],
  datasets: selectedSites.value.map((s, idx) => ({
    label: s.site_name,
    data: [
      s.total_suitability_score,
      s.solar_irradiance_score,
      s.area_score,
      s.grid_distance_score,
      s.slope_score,
      s.infrastructure_score,
    ],
    backgroundColor: palette[idx % palette.length].border,
    borderRadius: 4,
  })),
}));

function siteStrengthsAndWeaknesses(site: SiteRecord) {
  const params = [
    { label: "Solar Irradiance", score: site.solar_irradiance_score, detail: `${site.solar_irradiance_kwh} kWh/m²/d` },
    { label: "Land Area", score: site.area_score, detail: `${site.area_sqm.toLocaleString()} m²` },
    { label: "Grid Distance", score: site.grid_distance_score, detail: `${site.grid_distance_km} km` },
    { label: "Terrain Slope", score: site.slope_score, detail: `${site.slope_degrees}°` },
    { label: "Road Access", score: site.infrastructure_score, detail: `${site.road_distance_km} km` },
  ];
  const sorted = [...params].sort((a, b) => b.score - a.score);
  return {
    strengths: sorted.slice(0, 2),
    weaknesses: sorted.slice(-2).reverse(),
  };
}
</script>

<template>
  <div class="space-y-6">
    <!-- Site Selector Bar -->
    <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
      <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">
            Multi-Site Comparative Matrix (Select 2–4 Sites)
          </h2>
          <p class="text-xs text-slate-500 dark:text-slate-400">
            Selected: {{ selectedSites.length }} / 4 sites. Click sites below to toggle selection.
          </p>
        </div>
        <input
          v-model="search"
          type="text"
          placeholder="Filter sites to compare..."
          class="w-full md:w-64 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-1.5 text-xs"
        />
      </div>

      <!-- Selected Chips -->
      <div class="mt-3 flex flex-wrap gap-2">
        <div
          v-for="(s, idx) in selectedSites"
          :key="s.site_id"
          class="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium bg-slate-50 dark:bg-slate-800 border-slate-200 dark:border-slate-700"
        >
          <span class="h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: palette[idx % palette.length].border }"></span>
          <span>#{{ s.rank }} {{ s.site_name }}</span>
          <button
            v-if="selectedSites.length > 2"
            @click="store.toggleCompareSite(s.site_id)"
            class="text-slate-400 hover:text-red-500"
          >
            <X class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <!-- Picker Pills -->
      <div class="mt-3 max-h-36 overflow-y-auto flex flex-wrap gap-1.5 pt-3 border-t border-slate-100 dark:border-slate-800">
        <button
          v-for="s in filteredPickerSites"
          :key="s.site_id"
          @click="store.toggleCompareSite(s.site_id)"
          :disabled="!store.compareSiteIds.includes(s.site_id) && store.compareSiteIds.length >= 4"
          :class="
            store.compareSiteIds.includes(s.site_id)
              ? 'bg-emerald-600 text-white border-emerald-600'
              : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:bg-slate-50 disabled:opacity-40'
          "
          class="inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors"
        >
          <Check v-if="store.compareSiteIds.includes(s.site_id)" class="h-3 w-3" />
          <span>{{ s.site_name }} ({{ s.total_suitability_score.toFixed(1) }})</span>
        </button>
      </div>
    </div>

    <div v-if="loading" class="h-64 rounded-xl bg-white dark:bg-slate-900 animate-pulse"></div>

    <template v-else-if="selectedSites.length >= 2">
      <!-- Charts -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Multi-Criteria Suitability Radar" subtitle="Overlaid normalized scores (0–100)">
          <RadarChart :data="radarChartData" />
        </ChartCard>
        <ChartCard title="Score & Parameter Comparison" subtitle="Side-by-side performance across all dimensions">
          <BarChart :data="groupedBarData" :max-y="100" show-legend />
        </ChartCard>
      </div>

      <!-- Side-by-Side Comparison Matrix -->
      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-x-auto">
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500 dark:text-slate-400">
            <tr>
              <th class="px-5 py-3.5">Metric / Parameter</th>
              <th v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5">
                <div class="flex items-center gap-1.5">
                  <Award v-if="s.site_id === winnerId" class="h-4 w-4 text-emerald-500 shrink-0" />
                  <RouterLink :to="`/sites/${s.site_id}`" class="hover:underline text-slate-900 dark:text-white font-semibold">
                    {{ s.site_name }}
                  </RouterLink>
                </div>
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Final Rank & Category</td>
              <td v-for="(s, idx) in selectedSites" :key="s.site_id" class="px-5 py-3">
                <div class="flex items-center gap-2">
                  <span class="font-mono font-bold">#{{ idx + 1 }}</span>
                  <ScoreBadge :category="s.category" :score="s.total_suitability_score" />
                </div>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Region / Land Type</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 text-xs">
                {{ s.region }} · {{ s.land_type }}
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Solar Irradiance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 font-mono text-xs">
                {{ s.solar_irradiance_kwh }} kWh/m²/d (Score {{ s.solar_irradiance_score.toFixed(1) }})
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Available Land Area</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 font-mono text-xs">
                {{ s.area_sqm.toLocaleString() }} m² (~{{ s.estimated_capacity_mw }} MW · Score {{ s.area_score.toFixed(1) }})
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Power Grid Distance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 font-mono text-xs">
                {{ s.grid_distance_km }} km (Score {{ s.grid_distance_score.toFixed(1) }})
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Terrain Slope & Elevation</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 font-mono text-xs">
                {{ s.slope_degrees }}° / {{ s.elevation_m }} m (Score {{ s.slope_score.toFixed(1) }})
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3 font-medium text-slate-600 dark:text-slate-300">Road Infrastructure Proximity</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3 font-mono text-xs">
                {{ s.road_distance_km }} km (Score {{ s.infrastructure_score.toFixed(1) }})
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Strengths & Weaknesses Cards -->
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div
          v-for="(s, idx) in selectedSites"
          :key="s.site_id"
          :class="
            s.site_id === winnerId
              ? 'border-emerald-400 dark:border-emerald-600 ring-1 ring-emerald-400/40'
              : 'border-slate-200/80 dark:border-slate-800'
          "
          class="rounded-xl border bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <span class="text-[11px] font-mono uppercase text-slate-400">Comparison Rank #{{ idx + 1 }}</span>
              <h4 class="text-sm font-bold text-slate-900 dark:text-white">{{ s.site_name }}</h4>
            </div>
            <span v-if="s.site_id === winnerId" class="rounded-full bg-emerald-100 text-emerald-800 px-2 py-0.5 text-[10px] font-bold">
              TOP CHOICE
            </span>
          </div>
          <div>
            <p class="text-[11px] font-semibold uppercase text-emerald-600 mb-1">Top Strengths</p>
            <ul class="text-xs text-slate-600 dark:text-slate-300 space-y-1">
              <li v-for="st in siteStrengthsAndWeaknesses(s).strengths" :key="st.label">
                + {{ st.label }}: {{ st.detail }} ({{ st.score.toFixed(1) }})
              </li>
            </ul>
          </div>
          <div>
            <p class="text-[11px] font-semibold uppercase text-amber-600 mb-1">Relative Weaknesses</p>
            <ul class="text-xs text-slate-600 dark:text-slate-300 space-y-1">
              <li v-for="wk in siteStrengthsAndWeaknesses(s).weaknesses" :key="wk.label">
                - {{ wk.label }}: {{ wk.detail }} ({{ wk.score.toFixed(1) }})
              </li>
            </ul>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
