<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import L from "leaflet";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Compass,
  Copy,
  GitCompare,
  History,
  Lightbulb,
  MapPin,
  Maximize2,
  Mountain,
  Navigation,
  Route,
  Sun,
  Zap,
} from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import AiSiteAdvisorPanel from "@/components/AiSiteAdvisorPanel.vue";
import BarChart from "@/components/charts/BarChart.vue";
import ChartCard from "@/components/charts/ChartCard.vue";
import RadarChart from "@/components/charts/RadarChart.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { SiteDetailResponse } from "@/types/solar";

const route = useRoute();
const router = useRouter();
const store = useSolarStore();

const detail = ref<SiteDetailResponse | null>(null);
const loading = ref(true);
const error = ref<string | null>(null);
const copiedCoords = ref(false);
const miniMapRef = ref<HTMLDivElement | null>(null);
let miniMap: L.Map | null = null;

const siteId = computed(() => Number(route.params.id));

function renderMiniMap() {
  if (!miniMapRef.value || !detail.value) return;
  if (miniMap) {
    miniMap.remove();
    miniMap = null;
  }

  const s = detail.value.site;
  miniMap = L.map(miniMapRef.value, {
    center: [s.latitude, s.longitude],
    zoom: 11,
  });

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap",
  }).addTo(miniMap);

  L.circleMarker([s.latitude, s.longitude], {
    radius: 10,
    color: "#ffffff",
    weight: 2.5,
    fillColor: detail.value.analysis.category_hex,
    fillOpacity: 1,
  })
    .bindPopup(`<b>${s.site_name}</b><br/>Score: ${detail.value.analysis.total_suitability_score}`)
    .addTo(miniMap)
    .openPopup();

  for (const nb of detail.value.nearby_sites) {
    L.circleMarker([nb.latitude, nb.longitude], {
      radius: 6,
      color: "#ffffff",
      weight: 1.5,
      fillColor: nb.category_hex,
      fillOpacity: 0.85,
    })
      .bindPopup(`<b>${nb.site_name}</b><br/>${nb.distance_km} km away · Score: ${nb.total_suitability_score}`)
      .addTo(miniMap);
  }
}

async function loadSiteDetail() {
  loading.value = true;
  error.value = null;
  try {
    detail.value = await solarApi.getSiteDetail(siteId.value, store.activeRunId);
    loading.value = false;
    await nextTick();
    renderMiniMap();
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Failed to load site analysis details.";
    loading.value = false;
  }
}

onMounted(loadSiteDetail);
watch([siteId, () => store.activeRunId], loadSiteDetail);

onBeforeUnmount(() => {
  if (miniMap) {
    miniMap.remove();
    miniMap = null;
  }
});

const scoreCircumference = 2 * Math.PI * 34;
const scoreDashOffset = computed(() => {
  const score = detail.value?.analysis.total_suitability_score ?? 0;
  return scoreCircumference - (score / 100) * scoreCircumference;
});

const radarData = computed(() => {
  const comps = detail.value?.explainability.components ?? [];
  return {
    labels: comps.map((c) => c.label),
    datasets: [
      {
        label: detail.value?.site.site_name || "Site Score",
        data: comps.map((c) => c.score),
        backgroundColor: "rgba(16, 185, 129, 0.2)",
        borderColor: "#10b981",
        pointBackgroundColor: "#059669",
      },
    ],
  };
});

const contributionData = computed(() => {
  const comps = detail.value?.explainability.components ?? [];
  return {
    labels: comps.map((c) => c.label),
    datasets: [
      {
        label: "Normalized Score (0-100)",
        data: comps.map((c) => c.score),
        backgroundColor: "#3b82f6",
        borderRadius: 5,
      },
      {
        label: "Weighted Contribution",
        data: comps.map((c) => c.weighted_contribution),
        backgroundColor: "#10b981",
        borderRadius: 5,
      },
    ],
  };
});

async function copyCoordinates() {
  if (!detail.value) return;
  try {
    await navigator.clipboard.writeText(
      `${detail.value.site.latitude.toFixed(6)}, ${detail.value.site.longitude.toFixed(6)}`
    );
    copiedCoords.value = true;
    window.setTimeout(() => (copiedCoords.value = false), 1800);
  } catch {
    // Clipboard unavailable
  }
}

function ratingBadgeClass(rating: string) {
  switch (rating) {
    case "Optimal":
      return "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800";
    case "Good":
      return "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800";
    case "Moderate":
      return "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800";
    default:
      return "bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800";
  }
}

function addToCompare() {
  if (!detail.value) return;
  if (!store.compareSiteIds.includes(detail.value.site.site_id)) {
    store.toggleCompareSite(detail.value.site.site_id);
  }
  router.push("/compare");
}
</script>

<template>
  <div class="space-y-6">
    <!-- Breadcrumb & Action Bar -->
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3 text-xs">
        <button
          @click="router.back()"
          class="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
        >
          <ArrowLeft class="h-3.5 w-3.5" />
          Back
        </button>
        <span class="text-slate-400">/</span>
        <RouterLink to="/explorer" class="text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 font-medium">
          Geospatial Explorer
        </RouterLink>
        <span class="text-slate-400">/</span>
        <span class="font-semibold text-slate-900 dark:text-white">
          {{ detail?.site.site_name || `Site #${siteId}` }}
        </span>
      </div>

      <div class="flex items-center gap-2">
        <button
          v-if="detail"
          @click="addToCompare"
          class="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
        >
          <GitCompare class="h-3.5 w-3.5 text-emerald-600" />
          Compare Site
        </button>
        <RouterLink
          to="/explorer"
          class="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 dark:bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 dark:hover:bg-emerald-700 transition-colors"
        >
          <MapPin class="h-3.5 w-3.5" />
          View on Map
        </RouterLink>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <div v-else-if="loading" class="h-72 rounded-2xl bg-white dark:bg-slate-900 animate-pulse border border-slate-200 dark:border-slate-800"></div>

    <template v-else-if="detail">
      <!-- Site Hero Telemetry Card -->
      <div
        class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
      >
        <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div class="space-y-2">
            <div class="flex flex-wrap items-center gap-2">
              <span class="font-mono text-[11px] font-bold px-2.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                SITE #{{ detail.site.site_id }}
              </span>
              <span
                v-if="detail.analysis.rank"
                class="font-mono text-[11px] font-bold px-2.5 py-0.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200/80 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800"
              >
                Rank #{{ detail.analysis.rank }} of {{ detail.analysis.total_sites }}
              </span>
              <ScoreBadge :category="detail.analysis.category" />
            </div>

            <h2 class="font-display text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {{ detail.site.site_name }}
            </h2>

            <div class="flex flex-wrap items-center gap-3 text-sm text-slate-500 dark:text-slate-400">
              <span>{{ detail.site.region }}</span>
              <span>·</span>
              <span class="font-medium text-slate-700 dark:text-slate-300">{{ detail.site.land_type }}</span>
              <span>·</span>
              <button
                @click="copyCoordinates"
                class="inline-flex items-center gap-1.5 rounded-md bg-slate-100 dark:bg-slate-800 px-2 py-0.5 font-mono text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
              >
                <Compass class="h-3 w-3 text-emerald-600" />
                {{ detail.site.latitude.toFixed(5) }}, {{ detail.site.longitude.toFixed(5) }}
                <Copy class="h-3 w-3 text-slate-400" />
                <span v-if="copiedCoords" class="text-[10px] font-sans font-semibold text-emerald-600">Copied</span>
              </button>
            </div>
          </div>

          <!-- Score Ring + Capacity Box -->
          <div
            class="flex items-center gap-5 rounded-2xl bg-slate-50/90 dark:bg-slate-800/70 px-5 py-4 border border-slate-200/80 dark:border-slate-700 shrink-0"
          >
            <div class="relative h-20 w-20 flex items-center justify-center shrink-0">
              <svg class="h-20 w-20 -rotate-90" viewBox="0 0 80 80">
                <circle
                  cx="40"
                  cy="40"
                  r="34"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="6"
                  class="text-slate-200 dark:text-slate-700"
                />
                <circle
                  cx="40"
                  cy="40"
                  r="34"
                  fill="none"
                  :stroke="detail.analysis.category_hex"
                  stroke-width="6"
                  stroke-linecap="round"
                  :stroke-dasharray="scoreCircumference"
                  :stroke-dashoffset="scoreDashOffset"
                />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span class="font-mono text-lg font-bold leading-none" :style="{ color: detail.analysis.category_hex }">
                  {{ detail.analysis.total_suitability_score.toFixed(1) }}
                </span>
                <span class="text-[9px] font-semibold uppercase tracking-wider text-slate-400 mt-0.5">/ 100</span>
              </div>
            </div>

            <div class="h-12 w-px bg-slate-200 dark:bg-slate-700"></div>

            <div>
              <p class="text-[10px] font-bold uppercase tracking-[0.08em] text-slate-400">
                Est. PV Capacity
              </p>
              <p class="font-display text-2xl font-bold font-mono tabular-nums text-slate-900 dark:text-white mt-0.5">
                {{ detail.explainability.estimated_capacity_mw }} <span class="text-sm font-semibold text-slate-400">MW</span>
              </p>
              <p class="text-[11px] text-slate-500 mt-0.5">
                Run: {{ detail.analysis.run_name }}
              </p>
            </div>
          </div>
        </div>

        <div
          class="mt-5 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200/80 dark:border-emerald-900 px-4 py-3 text-xs text-emerald-900 dark:text-emerald-200 flex items-center gap-2"
        >
          <CheckCircle2 class="h-4 w-4 text-emerald-600 shrink-0" />
          <span><strong>Engineering Recommendation:</strong> {{ detail.analysis.recommendation }}</span>
        </div>

        <!-- 6 Raw Telemetry Metric Cards -->
        <div class="mt-5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Sun class="h-3.5 w-3.5 text-amber-500" />
              Solar Irradiance
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.solar_irradiance_kwh }} <span class="text-[11px] font-normal text-slate-400">kWh/m²/d</span>
            </p>
          </div>
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Maximize2 class="h-3.5 w-3.5 text-emerald-500" />
              Land Area
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.area_sqm.toLocaleString() }} <span class="text-[11px] font-normal text-slate-400">m²</span>
            </p>
          </div>
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Zap class="h-3.5 w-3.5 text-blue-500" />
              Grid Distance
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.grid_distance_km }} <span class="text-[11px] font-normal text-slate-400">km</span>
            </p>
          </div>
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Mountain class="h-3.5 w-3.5 text-violet-500" />
              Terrain Slope
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.slope_degrees }}°
            </p>
          </div>
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Route class="h-3.5 w-3.5 text-cyan-500" />
              Road Distance
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.road_distance_km }} <span class="text-[11px] font-normal text-slate-400">km</span>
            </p>
          </div>
          <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-3.5">
            <div class="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              <Compass class="h-3.5 w-3.5 text-slate-500" />
              Elevation
            </div>
            <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
              {{ detail.site.elevation_m }} <span class="text-[11px] font-normal text-slate-400">m ASL</span>
            </p>
          </div>
        </div>
      </div>

      <!-- 5 Explainable Scoring Components -->
      <div
        class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
      >
        <div class="flex items-center justify-between mb-4">
          <div>
            <h3 class="font-display text-base font-bold text-slate-900 dark:text-white">
              Explainable Component Scoring Breakdown
            </h3>
            <p class="text-xs text-slate-500 dark:text-slate-400">
              Deterministic threshold-based calculation and weighted contribution per evaluation criterion
            </p>
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
          <div
            v-for="comp in detail.explainability.components"
            :key="comp.key"
            class="rounded-xl border border-slate-200/90 dark:border-slate-800 p-4 flex flex-col justify-between bg-slate-50/50 dark:bg-slate-800/30 hover:border-slate-300 dark:hover:border-slate-700 transition-colors"
          >
            <div>
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-bold text-slate-800 dark:text-slate-200">{{ comp.label }}</span>
                <span :class="ratingBadgeClass(comp.rating)" class="rounded-full border px-2 py-0.5 text-[10px] font-semibold">
                  {{ comp.rating }}
                </span>
              </div>
              <div class="mt-2 flex items-baseline justify-between">
                <p class="font-mono text-sm font-bold text-slate-900 dark:text-white">
                  {{ comp.raw_value.toLocaleString() }} <span class="text-xs font-normal text-slate-400">{{ comp.unit }}</span>
                </p>
                <span class="font-mono text-sm font-bold text-emerald-600">{{ comp.score.toFixed(1) }}</span>
              </div>
              <div class="mt-2 h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                <div class="h-full bg-emerald-500 rounded-full transition-all" :style="{ width: `${comp.score}%` }"></div>
              </div>
              <p class="mt-3 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {{ comp.explanation }}
              </p>
            </div>
            <div class="mt-4 pt-2.5 border-t border-slate-200/70 dark:border-slate-700 flex items-center justify-between text-[11px] font-mono text-slate-500">
              <span>Weight {{ (comp.weight * 100).toFixed(0) }}%</span>
              <span class="font-bold text-slate-800 dark:text-slate-200">
                +{{ comp.weighted_contribution.toFixed(2) }} pts
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Charts + Mini Map -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <ChartCard title="Parameter Profile Radar" subtitle="Normalized 0–100 score envelope">
          <RadarChart :data="radarData" />
        </ChartCard>

        <ChartCard title="Score vs. Weighted Contribution" subtitle="Impact of active MCDA weights">
          <BarChart :data="contributionData" :max-y="100" show-legend />
        </ChartCard>

        <div
          class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] flex flex-col"
        >
          <div>
            <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">
              Site Coordinates & Nearby Sites (30 km)
            </h3>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Spatial proximity powered by PostgreSQL / PostGIS layer
            </p>
          </div>
          <div ref="miniMapRef" class="mt-3 h-52 rounded-xl overflow-hidden border border-slate-200 dark:border-slate-700"></div>
          <div class="mt-3 space-y-1">
            <RouterLink
              v-for="nb in detail.nearby_sites"
              :key="nb.site_id"
              :to="`/sites/${nb.site_id}`"
              class="flex items-center justify-between text-xs py-1.5 px-2.5 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
            >
              <span class="inline-flex items-center gap-1.5 truncate font-medium">
                <Navigation class="h-3 w-3 text-emerald-500 shrink-0" />
                {{ nb.site_name }}
              </span>
              <span class="font-mono text-slate-500 shrink-0">{{ nb.distance_km }} km · {{ nb.total_suitability_score.toFixed(1) }}</span>
            </RouterLink>
            <p v-if="detail.nearby_sites.length === 0" class="text-xs text-slate-400 py-2">
              No other candidate sites within 30 km radius.
            </p>
          </div>
        </div>
      </div>

      <!-- Strengths, Limitations, Opportunities -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div
          class="rounded-2xl border border-emerald-200/80 dark:border-emerald-900/60 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
        >
          <div class="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 font-display font-bold text-sm mb-3">
            <CheckCircle2 class="h-4 w-4" />
            Site Strengths
          </div>
          <ul class="space-y-2.5 text-xs text-slate-600 dark:text-slate-300">
            <li v-for="(item, idx) in detail.explainability.strengths" :key="idx" class="leading-relaxed flex gap-2">
              <span class="text-emerald-500 font-bold">•</span>
              <span>{{ item }}</span>
            </li>
          </ul>
        </div>

        <div
          class="rounded-2xl border border-amber-200/80 dark:border-amber-900/60 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
        >
          <div class="flex items-center gap-2 text-amber-700 dark:text-amber-400 font-display font-bold text-sm mb-3">
            <AlertTriangle class="h-4 w-4" />
            Site Limitations
          </div>
          <ul class="space-y-2.5 text-xs text-slate-600 dark:text-slate-300">
            <li v-for="(item, idx) in detail.explainability.limitations" :key="idx" class="leading-relaxed flex gap-2">
              <span class="text-amber-500 font-bold">•</span>
              <span>{{ item }}</span>
            </li>
          </ul>
        </div>

        <div
          class="rounded-2xl border border-blue-200/80 dark:border-blue-900/60 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
        >
          <div class="flex items-center gap-2 text-blue-700 dark:text-blue-400 font-display font-bold text-sm mb-3">
            <Lightbulb class="h-4 w-4" />
            Improvement Opportunities
          </div>
          <ul class="space-y-2.5 text-xs text-slate-600 dark:text-slate-300">
            <li
              v-for="(item, idx) in detail.explainability.improvement_opportunities"
              :key="idx"
              class="leading-relaxed flex gap-2"
            >
              <span class="text-blue-500 font-bold">•</span>
              <span>{{ item }}</span>
            </li>
          </ul>
        </div>
      </div>

      <!-- AI Solar Site Advisor (Google Gemini) -->
      <AiSiteAdvisorPanel :site-id="detail.site.site_id" :run-id="detail.analysis.run_id" />

      <!-- Historical Analysis Table -->
      <div
        v-if="detail.history.length > 0"
        class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
      >
        <div class="px-5 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center gap-2">
          <History class="h-4 w-4 text-slate-400" />
          <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">
            Site Score History Across Analysis Runs
          </h3>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase text-slate-500">
              <tr>
                <th class="px-4 py-3">Run</th>
                <th class="px-4 py-3">Solar</th>
                <th class="px-4 py-3">Area</th>
                <th class="px-4 py-3">Grid</th>
                <th class="px-4 py-3">Slope</th>
                <th class="px-4 py-3">Infra</th>
                <th class="px-4 py-3">Total Score</th>
                <th class="px-4 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
              <tr v-for="h in detail.history" :key="h.result_id" class="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                <td class="px-4 py-2.5 font-sans font-semibold text-slate-800 dark:text-slate-200">
                  #{{ h.run_id }} {{ h.run_name }}
                </td>
                <td class="px-4 py-2.5">{{ h.solar_irradiance_score.toFixed(1) }}</td>
                <td class="px-4 py-2.5">{{ h.area_score.toFixed(1) }}</td>
                <td class="px-4 py-2.5">{{ h.grid_distance_score.toFixed(1) }}</td>
                <td class="px-4 py-2.5">{{ h.slope_score.toFixed(1) }}</td>
                <td class="px-4 py-2.5">{{ h.infrastructure_score.toFixed(1) }}</td>
                <td class="px-4 py-2.5 font-bold text-emerald-600">{{ h.total_suitability_score.toFixed(2) }}</td>
                <td class="px-4 py-2.5 font-sans text-slate-500">{{ new Date(h.analysis_timestamp).toLocaleString() }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>
