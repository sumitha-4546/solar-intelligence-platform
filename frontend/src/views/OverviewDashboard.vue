<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import {
  Activity,
  Award,
  CheckCircle2,
  Compass,
  LandPlot,
  Layers,
  MapPin,
  TrendingUp,
} from "lucide-vue-next";
import KpiCard from "@/components/KpiCard.vue";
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
const error = ref<string | null>(null);

async function loadDashboard() {
  loading.value = true;
  error.value = null;
  try {
    stats.value = await solarApi.getStatistics({ run_id: store.activeRunId });
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Unable to load dashboard statistics from backend.";
  } finally {
    loading.value = false;
  }
}

onMounted(loadDashboard);
watch(() => store.activeRunId, loadDashboard);

const scoreDistData = computed(() => ({
  labels: stats.value?.score_distribution.map((b) => b.label) ?? [],
  datasets: [
    {
      label: "Sites",
      data: stats.value?.score_distribution.map((b) => b.count) ?? [],
      backgroundColor: stats.value?.score_distribution.map((b) => b.color) ?? [],
      borderRadius: 6,
    },
  ],
}));

const top10Data = computed(() => ({
  labels: stats.value?.top_sites.map((s) => s.site_name) ?? [],
  datasets: [
    {
      label: "Suitability Score",
      data: stats.value?.top_sites.map((s) => s.total_suitability_score) ?? [],
      backgroundColor: "#10b981",
      borderRadius: 5,
    },
  ],
}));

const regionalData = computed(() => ({
  labels: stats.value?.regional_distribution.map((r) => r.region) ?? [],
  datasets: [
    {
      label: "Average Score",
      data: stats.value?.regional_distribution.map((r) => r.avg_score) ?? [],
      backgroundColor: "#0ea5e9",
      borderRadius: 6,
    },
    {
      label: "Site Count",
      data: stats.value?.regional_distribution.map((r) => r.site_count) ?? [],
      backgroundColor: "#64748b",
      borderRadius: 6,
    },
  ],
}));

const landTypeData = computed(() => {
  const palette = ["#10b981", "#3b82f6", "#f59e0b", "#6366f1", "#ec4899", "#14b8a6", "#f97316", "#64748b"];
  const items = stats.value?.land_type_distribution ?? [];
  return {
    labels: items.map((l) => `${l.land_type} (${l.site_count})`),
    datasets: [
      {
        data: items.map((l) => l.site_count),
        backgroundColor: items.map((_, i) => palette[i % palette.length]),
        borderWidth: 0,
      },
    ],
  };
});

const irradianceData = computed(() => ({
  labels: stats.value?.irradiance_comparison.map((s) => s.site_name.slice(0, 18)) ?? [],
  datasets: [
    {
      label: "Irradiance Score (0-100)",
      data: stats.value?.irradiance_comparison.map((s) => s.solar_irradiance_score) ?? [],
      backgroundColor: "#f59e0b",
      borderRadius: 4,
    },
    {
      label: "Total Score (0-100)",
      data: stats.value?.irradiance_comparison.map((s) => s.total_suitability_score) ?? [],
      backgroundColor: "#10b981",
      borderRadius: 4,
    },
  ],
}));

const parameterAvgData = computed(() => {
  const p = stats.value?.parameter_averages;
  return {
    labels: ["Solar Irradiance", "Land Area", "Grid Proximity", "Terrain Slope", "Road Access"],
    datasets: [
      {
        label: "Portfolio Mean Score",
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
      },
    ],
  };
});
</script>

<template>
  <div class="space-y-6">
    <!-- Top Banner -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h2 class="text-xl font-bold text-slate-900 dark:text-white">
          Portfolio Suitability Intelligence
        </h2>
        <p class="text-sm text-slate-500 dark:text-slate-400">
          Live spatial assessment backed by PostgreSQL scoring metrics
          <span v-if="stats" class="font-medium text-slate-700 dark:text-slate-300">
            · Active Run: {{ stats.run_name }}
          </span>
        </p>
      </div>
      <div class="flex items-center gap-2.5">
        <RouterLink
          to="/explorer"
          class="inline-flex items-center gap-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 shadow-sm"
        >
          <Compass class="h-4 w-4 text-emerald-600" />
          Open Geospatial Map
        </RouterLink>
        <RouterLink
          to="/scoring"
          class="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700 shadow-sm"
        >
          <TrendingUp class="h-4 w-4" />
          Configure Weights
        </RouterLink>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <div v-else-if="loading" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
      <div
        v-for="n in 5"
        :key="n"
        class="h-28 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 animate-pulse"
      ></div>
    </div>

    <template v-else-if="stats">
      <!-- 5 KPI Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <KpiCard
          title="Total Solar Sites"
          :value="stats.kpis.total_sites"
          :subtitle="`${stats.regional_distribution.length} active region(s)`"
          :icon="MapPin"
          accent="slate"
        />
        <KpiCard
          title="Avg Suitability Score"
          :value="`${stats.kpis.average_score.toFixed(2)} / 100`"
          :subtitle="`Range ${stats.kpis.min_score.toFixed(1)} – ${stats.kpis.max_score.toFixed(1)}`"
          :icon="Activity"
          accent="blue"
        />
        <KpiCard
          title="Excellent Sites (80+)"
          :value="stats.kpis.excellent_sites"
          :subtitle="`${stats.kpis.good_sites} Good · ${stats.kpis.moderate_sites} Moderate`"
          :icon="CheckCircle2"
          accent="emerald"
        />
        <KpiCard
          title="Recommended Land Area"
          :value="`${(stats.kpis.recommended_land_area_sqm / 10000).toFixed(1)} ha`"
          :subtitle="`${stats.kpis.recommended_land_area_sqm.toLocaleString()} m² (~${stats.kpis.recommended_capacity_mw} MW)`"
          :icon="LandPlot"
          accent="amber"
        />
        <RouterLink
          v-if="stats.kpis.highest_scoring_site"
          :to="`/sites/${stats.kpis.highest_scoring_site.site_id}`"
          class="block hover:ring-2 hover:ring-emerald-500/40 rounded-xl transition-shadow"
        >
          <KpiCard
            title="Highest Scoring Location"
            :value="stats.kpis.highest_scoring_site.site_name"
            :subtitle="`Score ${stats.kpis.highest_scoring_site.total_suitability_score.toFixed(2)} · ${stats.kpis.highest_scoring_site.land_type}`"
            :icon="Award"
            accent="emerald"
          />
        </RouterLink>
      </div>

      <!-- 6 Visualizations Grid -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard
          title="Suitability Score Distribution"
          subtitle="Count of candidate sites across the 5 suitability tiers"
        >
          <BarChart :data="scoreDistData" />
        </ChartCard>

        <ChartCard
          title="Top 10 Recommended Solar Sites"
          subtitle="Ranked by composite multi-criteria suitability score"
        >
          <BarChart :data="top10Data" horizontal :max-y="100" />
        </ChartCard>

        <ChartCard
          title="Regional Site Distribution & Score"
          subtitle="Average suitability score and site inventory by region"
        >
          <BarChart :data="regionalData" show-legend />
        </ChartCard>

        <ChartCard
          title="Land Type Distribution"
          subtitle="Composition of candidate parcels by land classification"
        >
          <DoughnutChart :data="landTypeData" />
        </ChartCard>

        <ChartCard
          title="Solar Irradiance vs. Composite Score"
          subtitle="Comparing normalized solar resource against overall site suitability (top 12)"
        >
          <BarChart :data="irradianceData" :max-y="100" show-legend />
        </ChartCard>

        <ChartCard
          title="Individual Parameter Score Comparison"
          subtitle="Portfolio-wide mean normalized score across all 5 evaluation criteria"
        >
          <BarChart :data="parameterAvgData" :max-y="100" />
        </ChartCard>
      </div>

      <!-- Operational Tables & Activity -->
      <div class="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <!-- Highest Performing -->
        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="text-sm font-semibold text-slate-900 dark:text-white">Highest-Performing Locations</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Priority development pipeline</p>
            </div>
            <RouterLink to="/analytics" class="text-xs font-semibold text-emerald-600 hover:underline">
              Full Report
            </RouterLink>
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800">
            <RouterLink
              v-for="site in stats.top_sites.slice(0, 6)"
              :key="site.site_id"
              :to="`/sites/${site.site_id}`"
              class="flex items-center justify-between px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition-colors"
            >
              <div class="min-w-0 pr-3">
                <p class="text-sm font-medium text-slate-900 dark:text-white truncate">
                  #{{ site.rank }} {{ site.site_name }}
                </p>
                <p class="text-xs text-slate-500 dark:text-slate-400">
                  {{ site.land_type }} · {{ site.solar_irradiance_kwh }} kWh/m²/d · {{ (site.area_sqm / 1000).toFixed(0) }}k m²
                </p>
              </div>
              <ScoreBadge :category="site.category" :score="site.total_suitability_score" />
            </RouterLink>
          </div>
        </div>

        <!-- Low Suitability -->
        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="text-sm font-semibold text-slate-900 dark:text-white">Low-Suitability Locations</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Sites facing grid, slope, or scale constraints</p>
            </div>
            <Layers class="h-4 w-4 text-slate-400" />
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800">
            <RouterLink
              v-for="site in stats.bottom_sites.slice(0, 6)"
              :key="site.site_id"
              :to="`/sites/${site.site_id}`"
              class="flex items-center justify-between px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition-colors"
            >
              <div class="min-w-0 pr-3">
                <p class="text-sm font-medium text-slate-900 dark:text-white truncate">
                  #{{ site.rank }} {{ site.site_name }}
                </p>
                <p class="text-xs text-slate-500 dark:text-slate-400">
                  Grid {{ site.grid_distance_km }} km · Slope {{ site.slope_degrees }}° · {{ site.land_type }}
                </p>
              </div>
              <ScoreBadge :category="site.category" :score="site.total_suitability_score" />
            </RouterLink>
          </div>
        </div>

        <!-- Recent Analysis Activity -->
        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="text-sm font-semibold text-slate-900 dark:text-white">Recent Analysis Activity</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Persisted scoring runs & weight snapshots</p>
            </div>
            <RouterLink to="/scoring" class="text-xs font-semibold text-emerald-600 hover:underline">
              New Run
            </RouterLink>
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800">
            <div
              v-for="run in stats.recent_activity"
              :key="run.run_id"
              class="px-5 py-3.5 flex items-center justify-between gap-3"
            >
              <div class="min-w-0">
                <p class="text-sm font-medium text-slate-900 dark:text-white truncate">
                  #{{ run.run_id }} {{ run.name }}
                </p>
                <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  {{ run.sites_analyzed }} sites · Avg {{ run.average_score.toFixed(2) }} ·
                  {{ new Date(run.created_at).toLocaleString() }}
                </p>
              </div>
              <button
                @click="store.setActiveRun(run.run_id)"
                :class="
                  store.activeRunId === run.run_id
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200'
                "
                class="shrink-0 rounded-md px-2.5 py-1 text-xs font-semibold transition-colors"
              >
                {{ store.activeRunId === run.run_id ? "Active" : "Load" }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
