<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import { Award, Check, Search, Trophy, X } from "lucide-vue-next";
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

const winner = computed(() => selectedSites.value[0] ?? null);
const runnerUp = computed(() => selectedSites.value[1] ?? null);

const filteredPickerSites = computed(() => {
  const q = search.value.trim().toLowerCase();
  if (!q) return allSites.value;
  return allSites.value.filter(
    (s) => s.site_name.toLowerCase().includes(q) || s.land_type.toLowerCase().includes(q)
  );
});

const bestValues = computed(() => {
  if (selectedSites.value.length === 0) return null;
  return {
    irradiance: Math.max(...selectedSites.value.map((s) => s.solar_irradiance_kwh)),
    area: Math.max(...selectedSites.value.map((s) => s.area_sqm)),
    grid: Math.min(...selectedSites.value.map((s) => s.grid_distance_km)),
    slope: Math.min(...selectedSites.value.map((s) => s.slope_degrees)),
    road: Math.min(...selectedSites.value.map((s) => s.road_distance_km)),
  };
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
    <div
      class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
    >
      <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 class="font-display text-base font-bold text-slate-900 dark:text-white">
            Multi-Site Comparative Matrix (Select 2–4 Sites)
          </h2>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Selected <strong class="font-mono text-slate-800 dark:text-slate-200">{{ selectedSites.length }} / 4</strong> sites ·
            Click candidate pills below to add or swap locations.
          </p>
        </div>
        <div class="relative w-full md:w-72">
          <Search class="h-4 w-4 text-slate-400 absolute left-3 top-2" />
          <input
            v-model="search"
            type="text"
            placeholder="Filter sites to compare..."
            class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 pl-9 pr-3 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
          />
        </div>
      </div>

      <!-- Selected Chips -->
      <div class="mt-3.5 flex flex-wrap gap-2">
        <div
          v-for="(s, idx) in selectedSites"
          :key="s.site_id"
          class="inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold bg-slate-50 dark:bg-slate-800 border-slate-200 dark:border-slate-700 shadow-2xs"
        >
          <span class="h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: palette[idx % palette.length].border }"></span>
          <span class="font-mono text-slate-400">#{{ s.rank }}</span>
          <span>{{ s.site_name }}</span>
          <span class="font-mono text-emerald-600">{{ s.total_suitability_score.toFixed(1) }}</span>
          <button
            v-if="selectedSites.length > 2"
            @click="store.toggleCompareSite(s.site_id)"
            class="text-slate-400 hover:text-red-500 ml-0.5"
          >
            <X class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <!-- Picker Pills -->
      <div class="mt-3.5 max-h-36 overflow-y-auto flex flex-wrap gap-1.5 pt-3 border-t border-slate-100 dark:border-slate-800">
        <button
          v-for="s in filteredPickerSites"
          :key="s.site_id"
          @click="store.toggleCompareSite(s.site_id)"
          :disabled="!store.compareSiteIds.includes(s.site_id) && store.compareSiteIds.length >= 4"
          :class="
            store.compareSiteIds.includes(s.site_id)
              ? 'bg-emerald-600 text-white border-emerald-600 shadow-2xs'
              : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-40'
          "
          class="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors"
        >
          <Check v-if="store.compareSiteIds.includes(s.site_id)" class="h-3 w-3" />
          <span>{{ s.site_name }} ({{ s.total_suitability_score.toFixed(1) }})</span>
        </button>
      </div>
    </div>

    <div v-if="loading" class="h-64 rounded-2xl bg-white dark:bg-slate-900 animate-pulse"></div>

    <template v-else-if="selectedSites.length >= 2 && winner">
      <!-- Winner Highlight Banner -->
      <div
        class="rounded-2xl border border-emerald-200 dark:border-emerald-800/80 bg-emerald-50/70 dark:bg-emerald-950/30 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
      >
        <div class="flex items-center gap-3">
          <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm shrink-0">
            <Trophy class="h-5 w-5" />
          </div>
          <div>
            <p class="text-[11px] font-bold uppercase tracking-[0.08em] text-emerald-700 dark:text-emerald-300">
              Leading Candidate in Comparison
            </p>
            <p class="font-display text-base font-bold text-slate-900 dark:text-white">
              {{ winner.site_name }}
              <span class="font-mono text-emerald-700 dark:text-emerald-300 ml-1">
                ({{ winner.total_suitability_score.toFixed(2) }} / 100)
              </span>
            </p>
            <p v-if="runnerUp" class="text-xs text-slate-600 dark:text-slate-300">
              Leads {{ runnerUp.site_name }} by
              <strong class="font-mono">+{{ (winner.total_suitability_score - runnerUp.total_suitability_score).toFixed(2) }}</strong>
              pts · Est. {{ winner.estimated_capacity_mw }} MW capacity
            </p>
          </div>
        </div>
        <RouterLink
          :to="`/sites/${winner.site_id}`"
          class="inline-flex items-center justify-center rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 shrink-0"
        >
          Inspect Top Site &rarr;
        </RouterLink>
      </div>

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
      <div
        class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-x-auto"
      >
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
            <tr>
              <th class="px-5 py-3.5">Evaluation Metric</th>
              <th v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5">
                <div class="flex items-center gap-1.5">
                  <Award v-if="s.site_id === winner.site_id" class="h-4 w-4 text-emerald-500 shrink-0" />
                  <RouterLink :to="`/sites/${s.site_id}`" class="hover:underline text-slate-900 dark:text-white font-bold">
                    {{ s.site_name }}
                  </RouterLink>
                </div>
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Final Rank & Category</td>
              <td v-for="(s, idx) in selectedSites" :key="s.site_id" class="px-5 py-3.5">
                <div class="flex items-center gap-2">
                  <span class="font-mono font-bold">#{{ idx + 1 }}</span>
                  <ScoreBadge :category="s.category" :score="s.total_suitability_score" />
                </div>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Region / Land Type</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 text-xs">
                {{ s.region }} · {{ s.land_type }}
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Solar Irradiance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 font-mono text-xs">
                <span :class="bestValues && s.solar_irradiance_kwh === bestValues.irradiance ? 'text-emerald-600 font-bold' : ''">
                  {{ s.solar_irradiance_kwh }} kWh/m²/d
                </span>
                <span class="text-slate-400 ml-1">(Score {{ s.solar_irradiance_score.toFixed(1) }})</span>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Available Land Area</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 font-mono text-xs">
                <span :class="bestValues && s.area_sqm === bestValues.area ? 'text-emerald-600 font-bold' : ''">
                  {{ s.area_sqm.toLocaleString() }} m²
                </span>
                <span class="text-slate-400 ml-1">(~{{ s.estimated_capacity_mw }} MW)</span>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Power Grid Distance</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 font-mono text-xs">
                <span :class="bestValues && s.grid_distance_km === bestValues.grid ? 'text-emerald-600 font-bold' : ''">
                  {{ s.grid_distance_km }} km
                </span>
                <span class="text-slate-400 ml-1">(Score {{ s.grid_distance_score.toFixed(1) }})</span>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Terrain Slope & Elevation</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 font-mono text-xs">
                <span :class="bestValues && s.slope_degrees === bestValues.slope ? 'text-emerald-600 font-bold' : ''">
                  {{ s.slope_degrees }}°
                </span>
                <span class="text-slate-400 ml-1">/ {{ s.elevation_m }} m (Score {{ s.slope_score.toFixed(1) }})</span>
              </td>
            </tr>
            <tr>
              <td class="px-5 py-3.5 font-semibold text-slate-600 dark:text-slate-300">Road Infrastructure Proximity</td>
              <td v-for="s in selectedSites" :key="s.site_id" class="px-5 py-3.5 font-mono text-xs">
                <span :class="bestValues && s.road_distance_km === bestValues.road ? 'text-emerald-600 font-bold' : ''">
                  {{ s.road_distance_km }} km
                </span>
                <span class="text-slate-400 ml-1">(Score {{ s.infrastructure_score.toFixed(1) }})</span>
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
            s.site_id === winner.site_id
              ? 'border-emerald-400 dark:border-emerald-600 ring-1 ring-emerald-400/40'
              : 'border-slate-200/80 dark:border-slate-800'
          "
          class="rounded-2xl border bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] space-y-3.5"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <span class="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">
                Comparison Rank #{{ idx + 1 }}
              </span>
              <h4 class="font-display text-sm font-bold text-slate-900 dark:text-white mt-0.5">{{ s.site_name }}</h4>
            </div>
            <span
              v-if="s.site_id === winner.site_id"
              class="rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 px-2.5 py-0.5 text-[10px] font-bold"
            >
              TOP CHOICE
            </span>
          </div>
          <div>
            <p class="text-[10px] font-bold uppercase tracking-[0.08em] text-emerald-600 mb-1.5">Top Strengths</p>
            <ul class="text-xs text-slate-600 dark:text-slate-300 space-y-1.5">
              <li v-for="st in siteStrengthsAndWeaknesses(s).strengths" :key="st.label" class="leading-snug">
                + <strong>{{ st.label }}</strong>: {{ st.detail }} <span class="font-mono text-slate-400">({{ st.score.toFixed(1) }})</span>
              </li>
            </ul>
          </div>
          <div class="pt-2 border-t border-slate-100 dark:border-slate-800">
            <p class="text-[10px] font-bold uppercase tracking-[0.08em] text-amber-600 mb-1.5">Relative Weaknesses</p>
            <ul class="text-xs text-slate-600 dark:text-slate-300 space-y-1.5">
              <li v-for="wk in siteStrengthsAndWeaknesses(s).weaknesses" :key="wk.label" class="leading-snug">
                - <strong>{{ wk.label }}</strong>: {{ wk.detail }} <span class="font-mono text-slate-400">({{ wk.score.toFixed(1) }})</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
