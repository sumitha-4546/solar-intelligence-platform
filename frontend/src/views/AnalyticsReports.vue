<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import { Download, FileJson, RotateCcw } from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import BarChart from "@/components/charts/BarChart.vue";
import ChartCard from "@/components/charts/ChartCard.vue";
import DoughnutChart from "@/components/charts/DoughnutChart.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { StatisticsResponse } from "@/types/solar";

const store = useSolarStore();
const stats = ref<StatisticsResponse | null>(null);
const loading = ref(true);

const filters = reactive({
  region: "",
  land_type: "",
  min_score: 0,
  max_score: 100,
});

async function loadAnalytics() {
  loading.value = true;
  try {
    stats.value = await solarApi.getStatistics({
      region: filters.region,
      land_type: filters.land_type,
      min_score: filters.min_score,
      max_score: filters.max_score,
      run_id: store.activeRunId,
    });
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.region = "";
  filters.land_type = "";
  filters.min_score = 0;
  filters.max_score = 100;
  loadAnalytics();
}

function triggerExport(format: "csv" | "json") {
  const url = solarApi.getExportUrl(format, {
    region: filters.region,
    land_type: filters.land_type,
    min_score: filters.min_score,
    max_score: filters.max_score,
    run_id: store.activeRunId,
  });
  window.open(url, "_blank");
}

onMounted(loadAnalytics);
watch(
  () => [filters.region, filters.land_type, filters.min_score, filters.max_score, store.activeRunId],
  loadAnalytics
);

const scoreDistData = computed(() => ({
  labels: stats.value?.score_distribution.map((b) => b.label) ?? [],
  datasets: [
    {
      label: "Sites",
      data: stats.value?.score_distribution.map((b) => b.count) ?? [],
      backgroundColor: stats.value?.score_distribution.map((b) => b.color) ?? [],
      borderRadius: 6,
      maxBarThickness: 44,
    },
  ],
}));

const categoryChartData = computed(() => ({
  labels: stats.value?.category_distribution.map((c) => `${c.category} (${c.percentage}%)`) ?? [],
  datasets: [
    {
      data: stats.value?.category_distribution.map((c) => c.count) ?? [],
      backgroundColor: stats.value?.category_distribution.map((c) => c.color) ?? [],
      borderWidth: 2,
      borderColor: store.darkMode ? "#0f172a" : "#ffffff",
    },
  ],
}));

const landAvgData = computed(() => ({
  labels: stats.value?.land_type_distribution.map((l) => l.land_type) ?? [],
  datasets: [
    {
      label: "Average Suitability Score",
      data: stats.value?.land_type_distribution.map((l) => l.avg_score) ?? [],
      backgroundColor: "#10b981",
      borderRadius: 5,
      barThickness: 18,
    },
  ],
}));

const paramChartData = computed(() => {
  const p = stats.value?.parameter_averages;
  return {
    labels: ["Solar Irradiance", "Land Area", "Grid Proximity", "Terrain Slope", "Road Access"],
    datasets: [
      {
        label: "Mean Component Score",
        data: p
          ? [
              p.solar_irradiance_score,
              p.area_score,
              p.grid_distance_score,
              p.slope_score,
              p.infrastructure_score,
            ]
          : [],
        backgroundColor: ["#f59e0b", "#10b981", "#3b82f6", "#8b5cf6", "#06b6d4"],
        borderRadius: 6,
        maxBarThickness: 44,
      },
    ],
  };
});
</script>

<template>
  <div class="space-y-6">
    <!-- Filter & Export Control Bar -->
    <div
      class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
    >
      <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div class="grid grid-cols-1 sm:grid-cols-4 gap-3 flex-1">
          <div>
            <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 mb-1.5">Region</label>
            <select
              v-model="filters.region"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-xs"
            >
              <option value="">All Regions</option>
              <option v-for="r in stats?.filter_options.regions ?? []" :key="r" :value="r">{{ r }}</option>
            </select>
          </div>
          <div>
            <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 mb-1.5">Land Type</label>
            <select
              v-model="filters.land_type"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-xs"
            >
              <option value="">All Land Types</option>
              <option v-for="lt in stats?.filter_options.land_types ?? []" :key="lt" :value="lt">{{ lt }}</option>
            </select>
          </div>
          <div>
            <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 mb-1.5">Min Score</label>
            <input
              v-model.number="filters.min_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-xs font-mono"
            />
          </div>
          <div>
            <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 mb-1.5">Max Score</label>
            <input
              v-model.number="filters.max_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-xs font-mono"
            />
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button
            @click="resetFilters"
            class="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            @click="triggerExport('csv')"
            class="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 shadow-xs transition-colors"
          >
            <Download class="h-3.5 w-3.5" />
            Export CSV
          </button>
          <button
            @click="triggerExport('json')"
            class="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 dark:bg-slate-700 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 shadow-xs transition-colors"
          >
            <FileJson class="h-3.5 w-3.5" />
            Export JSON
          </button>
        </div>
      </div>

      <!-- Active Scope Strip -->
      <div
        v-if="stats"
        class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs"
      >
        <div>
          <span class="text-slate-400 block text-[11px]">Matching Sites</span>
          <span class="font-mono font-bold text-sm text-slate-900 dark:text-white">{{ stats.kpis.total_sites }}</span>
        </div>
        <div>
          <span class="text-slate-400 block text-[11px]">Filtered Mean Score</span>
          <span class="font-mono font-bold text-sm text-slate-900 dark:text-white">{{ stats.kpis.average_score.toFixed(2) }}</span>
        </div>
        <div>
          <span class="text-slate-400 block text-[11px]">Total Land Area</span>
          <span class="font-mono font-bold text-sm text-slate-900 dark:text-white">
            {{ (stats.kpis.total_land_area_sqm / 10000).toFixed(1) }} ha
          </span>
        </div>
        <div>
          <span class="text-slate-400 block text-[11px]">Recommended Capacity (60+)</span>
          <span class="font-mono font-bold text-sm text-emerald-600">{{ stats.kpis.recommended_capacity_mw }} MW</span>
        </div>
      </div>
    </div>

    <div v-if="loading" class="h-64 rounded-2xl bg-white dark:bg-slate-900 animate-pulse"></div>

    <template v-else-if="stats">
      <!-- Summary Charts -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Score Distribution" subtitle="Filtered candidate site counts">
          <BarChart :data="scoreDistData" />
        </ChartCard>

        <ChartCard title="Suitability Category Distribution" subtitle="Portfolio tier breakdown">
          <DoughnutChart :data="categoryChartData" />
        </ChartCard>

        <ChartCard title="Land-Type Suitability Analysis" subtitle="Average suitability score by land classification">
          <BarChart :data="landAvgData" horizontal :max-y="100" />
        </ChartCard>

        <ChartCard title="Parameter-Wise Average Performance" subtitle="Mean normalized score across filtered sites">
          <BarChart :data="paramChartData" :max-y="100" />
        </ChartCard>
      </div>

      <!-- Regional & Land Type Analytical Tables -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800">
            <h3 class="font-display text-sm font-bold">Regional Analysis Summary</h3>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left">
              <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th class="px-4 py-3">Region</th>
                  <th class="px-4 py-3">Sites</th>
                  <th class="px-4 py-3">Avg Score</th>
                  <th class="px-4 py-3">Max Score</th>
                  <th class="px-4 py-3">Total Area</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                <tr v-for="reg in stats.regional_distribution" :key="reg.region" class="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td class="px-4 py-3 font-semibold">{{ reg.region }}</td>
                  <td class="px-4 py-3 font-mono">{{ reg.site_count }}</td>
                  <td class="px-4 py-3 font-mono font-bold text-emerald-600">{{ reg.avg_score.toFixed(2) }}</td>
                  <td class="px-4 py-3 font-mono">{{ reg.max_score.toFixed(2) }}</td>
                  <td class="px-4 py-3 font-mono">{{ reg.total_area_sqm.toLocaleString() }} m²</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800">
            <h3 class="font-display text-sm font-bold">Land-Type Breakdown</h3>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left">
              <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th class="px-4 py-3">Land Type</th>
                  <th class="px-4 py-3">Sites</th>
                  <th class="px-4 py-3">Avg Score</th>
                  <th class="px-4 py-3">Max Score</th>
                  <th class="px-4 py-3">Total Area</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                <tr v-for="lt in stats.land_type_distribution" :key="lt.land_type" class="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td class="px-4 py-3 font-semibold">{{ lt.land_type }}</td>
                  <td class="px-4 py-3 font-mono">{{ lt.site_count }}</td>
                  <td class="px-4 py-3 font-mono font-bold text-emerald-600">{{ lt.avg_score.toFixed(2) }}</td>
                  <td class="px-4 py-3 font-mono">{{ lt.max_score.toFixed(2) }}</td>
                  <td class="px-4 py-3 font-mono">{{ lt.total_area_sqm.toLocaleString() }} m²</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Top 10 & Bottom 10 Tables -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800">
            <h3 class="font-display text-sm font-bold text-emerald-700 dark:text-emerald-400">Top 10 Recommended Sites</h3>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left">
              <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th class="px-4 py-2.5">Rank</th>
                  <th class="px-4 py-2.5">Site</th>
                  <th class="px-4 py-2.5">Irradiance</th>
                  <th class="px-4 py-2.5">Score</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                <tr v-for="s in stats.top_sites" :key="s.site_id" class="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td class="px-4 py-2.5 font-mono font-bold">#{{ s.rank }}</td>
                  <td class="px-4 py-2.5">
                    <RouterLink :to="`/sites/${s.site_id}`" class="font-semibold hover:text-emerald-600 hover:underline">
                      {{ s.site_name }}
                    </RouterLink>
                  </td>
                  <td class="px-4 py-2.5 font-mono">{{ s.solar_irradiance_kwh }} kWh</td>
                  <td class="px-4 py-2.5"><ScoreBadge :category="s.category" :score="s.total_suitability_score" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800">
            <h3 class="font-display text-sm font-bold text-orange-700 dark:text-orange-400">Bottom 10 Sites (Lowest Suitability)</h3>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-xs text-left">
              <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th class="px-4 py-2.5">Rank</th>
                  <th class="px-4 py-2.5">Site</th>
                  <th class="px-4 py-2.5">Slope / Grid</th>
                  <th class="px-4 py-2.5">Score</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                <tr v-for="s in stats.bottom_sites" :key="s.site_id" class="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td class="px-4 py-2.5 font-mono font-bold">#{{ s.rank }}</td>
                  <td class="px-4 py-2.5">
                    <RouterLink :to="`/sites/${s.site_id}`" class="font-semibold hover:text-emerald-600 hover:underline">
                      {{ s.site_name }}
                    </RouterLink>
                  </td>
                  <td class="px-4 py-2.5 font-mono">{{ s.slope_degrees }}° · {{ s.grid_distance_km }} km</td>
                  <td class="px-4 py-2.5"><ScoreBadge :category="s.category" :score="s.total_suitability_score" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
