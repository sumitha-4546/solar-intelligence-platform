<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import {
  Activity,
  Award,
  CheckCircle2,
  ChevronRight,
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
      borderSkipped: false as const,
      maxBarThickness: 44,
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
      borderSkipped: false as const,
      barThickness: 16,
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
      maxBarThickness: 40,
    },
    {
      label: "Site Count",
      data: stats.value?.regional_distribution.map((r) => r.site_count) ?? [],
      backgroundColor: "#64748b",
      borderRadius: 6,
      maxBarThickness: 40,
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
        borderWidth: 2,
        borderColor: store.darkMode ? "#0f172a" : "#ffffff",
      },
    ],
  };
});

const irradianceData = computed(() => ({
  labels: stats.value?.irradiance_comparison.map((s) => s.site_name.slice(0, 16)) ?? [],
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
        maxBarThickness: 42,
      },
    ],
  };
});

const excellentPct = computed(() => {
  if (!stats.value || stats.value.kpis.total_sites === 0) return "0";
  return ((stats.value.kpis.excellent_sites / stats.value.kpis.total_sites) * 100).toFixed(0);
});
</script>

<template>
  <div class="space-y-6">
    <!-- Executive Intelligence Header -->
    <div
      class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 sm:p-6 shadow-[0_1px_2px_rgba(15,23,42,0.04)] flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4"
    >
      <div>
        <div class="flex flex-wrap items-center gap-2">
          <span
            class="inline-flex items-center rounded-md bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200/80 dark:border-emerald-800 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300"
          >
            Portfolio Intelligence
          </span>
          <span v-if="stats" class="text-xs text-slate-500 dark:text-slate-400 font-medium">
            Active Run: <strong class="text-slate-800 dark:text-slate-200">{{ stats.run_name }}</strong>
          </span>
        </div>
        <h2 class="mt-2 font-display text-xl sm:text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Portfolio Suitability Intelligence
        </h2>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Real-time geospatial screening and multi-criteria scoring across all candidate solar assets.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <RouterLink
          to="/explorer"
          class="inline-flex items-center gap-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-4 py-2.5 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
        >
          <Compass class="h-4 w-4 text-emerald-600" />
          Open Geospatial Map
        </RouterLink>
        <RouterLink
          to="/scoring"
          class="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700 shadow-sm transition-colors"
        >
          <TrendingUp class="h-4 w-4" />
          Configure Weights
        </RouterLink>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <div v-else-if="loading" class="space-y-5">
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <div
          v-for="n in 5"
          :key="n"
          class="h-28 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 animate-pulse"
        ></div>
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div
          v-for="n in 4"
          :key="n"
          class="h-72 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 animate-pulse"
        ></div>
      </div>
    </div>

    <template v-else-if="stats">
      <!-- 5 KPI Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <KpiCard
          title="Total Solar Sites"
          :value="stats.kpis.total_sites"
          :subtitle="`${stats.regional_distribution.length} active region(s) · ${stats.land_type_distribution.length} land classes`"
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
          :subtitle="`${excellentPct}% of portfolio · ${stats.kpis.good_sites} Good · ${stats.kpis.moderate_sites} Mod`"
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
          class="block rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          <KpiCard
            title="Highest Scoring Location"
            :value="stats.kpis.highest_scoring_site.site_name"
            :subtitle="`Score ${stats.kpis.highest_scoring_site.total_suitability_score.toFixed(2)} · Inspect Site →`"
            :icon="Award"
            accent="emerald"
            interactive
          />
        </RouterLink>
      </div>

      <!-- Tier Composition Strip -->
      <div
        class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 px-5 py-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
      >
        <div class="flex flex-wrap items-center justify-between gap-2 mb-2.5">
          <span class="text-xs font-bold uppercase tracking-[0.08em] text-slate-500 dark:text-slate-400">
            Portfolio Readiness Distribution
          </span>
          <div class="flex flex-wrap items-center gap-3 text-xs">
            <span
              v-for="cat in stats.category_distribution"
              :key="cat.category"
              class="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-300"
            >
              <span class="h-2 w-2 rounded-full" :style="{ backgroundColor: cat.color }"></span>
              <span class="font-medium">{{ cat.category }}</span>
              <span class="font-mono text-slate-400">{{ cat.count }} ({{ cat.percentage }}%)</span>
            </span>
          </div>
        </div>
        <div class="h-2.5 w-full rounded-full overflow-hidden flex bg-slate-100 dark:bg-slate-800 gap-0.5">
          <div
            v-for="cat in stats.category_distribution"
            :key="cat.category"
            v-show="cat.count > 0"
            :style="{ width: `${cat.percentage}%`, backgroundColor: cat.color }"
            :title="`${cat.category}: ${cat.count} sites (${cat.percentage}%)`"
          ></div>
        </div>
      </div>

      <!-- 6 Visualizations Grid -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard
          title="Suitability Score Distribution"
          subtitle="Candidate site count across the 5 suitability rating tiers"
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
          subtitle="Normalized solar resource against overall site suitability (top 12)"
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
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden flex flex-col"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">Highest-Performing Locations</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Priority development pipeline</p>
            </div>
            <RouterLink to="/analytics" class="text-xs font-semibold text-emerald-600 hover:text-emerald-700 hover:underline">
              Full Report &rarr;
            </RouterLink>
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800 flex-1">
            <RouterLink
              v-for="site in stats.top_sites.slice(0, 6)"
              :key="site.site_id"
              :to="`/sites/${site.site_id}`"
              class="group flex items-center justify-between px-5 py-3 hover:bg-slate-50/90 dark:hover:bg-slate-800/50 transition-colors"
            >
              <div class="flex items-center gap-3 min-w-0 pr-3">
                <span
                  class="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-emerald-50 dark:bg-emerald-950/60 font-mono text-[11px] font-bold text-emerald-700 dark:text-emerald-300"
                >
                  {{ site.rank }}
                </span>
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-slate-900 dark:text-white truncate group-hover:text-emerald-600 transition-colors">
                    {{ site.site_name }}
                  </p>
                  <p class="text-xs text-slate-500 dark:text-slate-400 truncate">
                    {{ site.land_type }} · {{ site.solar_irradiance_kwh }} kWh/m²/d · {{ (site.area_sqm / 1000).toFixed(0) }}k m²
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <ScoreBadge :category="site.category" :score="site.total_suitability_score" />
                <ChevronRight class="h-3.5 w-3.5 text-slate-300 group-hover:text-slate-500 transition-colors" />
              </div>
            </RouterLink>
          </div>
        </div>

        <!-- Low Suitability -->
        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden flex flex-col"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">Low-Suitability Locations</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Sites facing grid, slope, or scale constraints</p>
            </div>
            <Layers class="h-4 w-4 text-slate-400" />
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800 flex-1">
            <RouterLink
              v-for="site in stats.bottom_sites.slice(0, 6)"
              :key="site.site_id"
              :to="`/sites/${site.site_id}`"
              class="group flex items-center justify-between px-5 py-3 hover:bg-slate-50/90 dark:hover:bg-slate-800/50 transition-colors"
            >
              <div class="flex items-center gap-3 min-w-0 pr-3">
                <span
                  class="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-slate-100 dark:bg-slate-800 font-mono text-[11px] font-bold text-slate-600 dark:text-slate-300"
                >
                  {{ site.rank }}
                </span>
                <div class="min-w-0">
                  <p class="text-sm font-semibold text-slate-900 dark:text-white truncate group-hover:text-emerald-600 transition-colors">
                    {{ site.site_name }}
                  </p>
                  <p class="text-xs text-slate-500 dark:text-slate-400 truncate">
                    Grid {{ site.grid_distance_km }} km · Slope {{ site.slope_degrees }}° · {{ site.land_type }}
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <ScoreBadge :category="site.category" :score="site.total_suitability_score" />
                <ChevronRight class="h-3.5 w-3.5 text-slate-300 group-hover:text-slate-500 transition-colors" />
              </div>
            </RouterLink>
          </div>
        </div>

        <!-- Recent Analysis Activity -->
        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden flex flex-col"
        >
          <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">Recent Analysis Activity</h3>
              <p class="text-xs text-slate-500 dark:text-slate-400">Persisted scoring runs & weight snapshots</p>
            </div>
            <RouterLink to="/scoring" class="text-xs font-semibold text-emerald-600 hover:text-emerald-700 hover:underline">
              New Run &rarr;
            </RouterLink>
          </div>
          <div class="divide-y divide-slate-100 dark:divide-slate-800 flex-1">
            <div
              v-for="run in stats.recent_activity"
              :key="run.run_id"
              class="px-5 py-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors"
            >
              <div class="min-w-0">
                <p class="text-sm font-semibold text-slate-900 dark:text-white truncate">
                  #{{ run.run_id }} {{ run.name }}
                </p>
                <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5 font-mono">
                  {{ run.sites_analyzed }} sites · Avg {{ run.average_score.toFixed(2) }}
                </p>
                <p class="text-[11px] text-slate-400 mt-0.5">
                  {{ new Date(run.created_at).toLocaleString() }}
                </p>
              </div>
              <button
                @click="store.setActiveRun(run.run_id)"
                :class="
                  store.activeRunId === run.run_id
                    ? 'bg-emerald-600 text-white shadow-xs'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                "
                class="shrink-0 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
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
