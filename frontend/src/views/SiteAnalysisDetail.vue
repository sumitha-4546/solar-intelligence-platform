<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import L from "leaflet";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  GitCompare,
  Lightbulb,
  MapPin,
  Navigation,
} from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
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
    setTimeout(renderMiniMap, 40);
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Failed to load site analysis details.";
  } finally {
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
    <div class="flex flex-wrap items-center justify-between gap-3">
      <button
        @click="router.back()"
        class="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white"
      >
        <ArrowLeft class="h-4 w-4" />
        Back
      </button>

      <div class="flex items-center gap-2">
        <button
          v-if="detail"
          @click="addToCompare"
          class="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800"
        >
          <GitCompare class="h-3.5 w-3.5 text-emerald-600" />
          Compare Site
        </button>
        <RouterLink
          to="/explorer"
          class="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 dark:bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
        >
          <MapPin class="h-3.5 w-3.5" />
          View on Map
        </RouterLink>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {{ error }}
    </div>

    <div v-else-if="loading" class="h-64 rounded-xl bg-white dark:bg-slate-900 animate-pulse border border-slate-200 dark:border-slate-800"></div>

    <template v-else-if="detail">
      <!-- Site Header Card -->
      <div
        class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm"
      >
        <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <div class="flex flex-wrap items-center gap-2.5">
              <span class="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                SITE #{{ detail.site.site_id }}
              </span>
              <span v-if="detail.analysis.rank" class="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                Rank #{{ detail.analysis.rank }} of {{ detail.analysis.total_sites }}
              </span>
              <ScoreBadge :category="detail.analysis.category" />
            </div>
            <h2 class="mt-2 text-2xl font-bold text-slate-900 dark:text-white">{{ detail.site.site_name }}</h2>
            <p class="text-sm text-slate-500 dark:text-slate-400 mt-1">
              {{ detail.site.region }} · {{ detail.site.land_type }} · Coordinates:
              <span class="font-mono">{{ detail.site.latitude.toFixed(5) }}, {{ detail.site.longitude.toFixed(5) }}</span>
            </p>
          </div>

          <div class="flex items-center gap-5 rounded-xl bg-slate-50 dark:bg-slate-800/70 px-5 py-4 border border-slate-200/70 dark:border-slate-700">
            <div>
              <p class="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Suitability Score
              </p>
              <p class="text-3xl font-bold font-mono tabular-nums" :style="{ color: detail.analysis.category_hex }">
                {{ detail.analysis.total_suitability_score.toFixed(2) }}
                <span class="text-sm font-normal text-slate-400">/ 100</span>
              </p>
            </div>
            <div class="h-10 w-px bg-slate-200 dark:bg-slate-700"></div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Est. Capacity
              </p>
              <p class="text-xl font-bold font-mono tabular-nums text-slate-900 dark:text-white">
                {{ detail.explainability.estimated_capacity_mw }} MW
              </p>
            </div>
          </div>
        </div>

        <div class="mt-4 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200/70 dark:border-emerald-900 px-4 py-2.5 text-xs text-emerald-900 dark:text-emerald-200">
          <strong>Engineering Recommendation:</strong> {{ detail.analysis.recommendation }}
        </div>

        <!-- All 10 Site Telemetry Metrics -->
        <div class="mt-5 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Solar Irradiance</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.solar_irradiance_kwh }} kWh/m²/d</span>
          </div>
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Land Area</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.area_sqm.toLocaleString() }} m²</span>
          </div>
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Grid Distance</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.grid_distance_km }} km</span>
          </div>
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Terrain Slope</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.slope_degrees }}°</span>
          </div>
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Road Distance</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.road_distance_km }} km</span>
          </div>
          <div class="rounded-lg border border-slate-200/70 dark:border-slate-800 p-3">
            <span class="text-[11px] text-slate-500 dark:text-slate-400 block">Elevation</span>
            <span class="font-mono text-sm font-bold">{{ detail.site.elevation_m }} m</span>
          </div>
        </div>
      </div>

      <!-- 5 Explainable Scoring Components -->
      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm">
        <h3 class="text-base font-semibold text-slate-900 dark:text-white mb-4">
          Explainable Component Scoring Breakdown
        </h3>
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
          <div
            v-for="comp in detail.explainability.components"
            :key="comp.key"
            class="rounded-xl border border-slate-200 dark:border-slate-800 p-4 flex flex-col justify-between bg-slate-50/50 dark:bg-slate-800/30"
          >
            <div>
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-slate-700 dark:text-slate-200">{{ comp.label }}</span>
                <span class="font-mono text-xs font-bold text-emerald-600">{{ comp.score.toFixed(1) }}</span>
              </div>
              <p class="mt-1 font-mono text-sm font-bold text-slate-900 dark:text-white">
                {{ comp.raw_value.toLocaleString() }} {{ comp.unit }}
              </p>
              <div class="mt-2 h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                <div class="h-full bg-emerald-500 rounded-full" :style="{ width: `${comp.score}%` }"></div>
              </div>
              <p class="mt-3 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {{ comp.explanation }}
              </p>
            </div>
            <div class="mt-3 pt-2.5 border-t border-slate-200/70 dark:border-slate-700 flex items-center justify-between text-[11px] font-mono text-slate-500">
              <span>Weight: {{ (comp.weight * 100).toFixed(0) }}%</span>
              <span class="font-semibold text-slate-800 dark:text-slate-200">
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

        <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm flex flex-col">
          <h3 class="text-sm font-semibold text-slate-900 dark:text-white">Site Coordinates & Nearby Sites (30 km)</h3>
          <div ref="miniMapRef" class="mt-3 h-48 rounded-lg overflow-hidden border border-slate-200 dark:border-slate-700"></div>
          <div class="mt-3 space-y-1.5">
            <RouterLink
              v-for="nb in detail.nearby_sites"
              :key="nb.site_id"
              :to="`/sites/${nb.site_id}`"
              class="flex items-center justify-between text-xs py-1 px-2 rounded hover:bg-slate-50 dark:hover:bg-slate-800"
            >
              <span class="inline-flex items-center gap-1.5 truncate">
                <Navigation class="h-3 w-3 text-slate-400" />
                {{ nb.site_name }}
              </span>
              <span class="font-mono text-slate-500 shrink-0">{{ nb.distance_km }} km · {{ nb.total_suitability_score.toFixed(1) }}</span>
            </RouterLink>
          </div>
        </div>
      </div>

      <!-- Strengths, Limitations, Opportunities -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div class="rounded-xl border border-emerald-200/80 dark:border-emerald-900/60 bg-white dark:bg-slate-900 p-5 shadow-sm">
          <div class="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 font-semibold text-sm mb-3">
            <CheckCircle2 class="h-4 w-4" />
            Site Strengths
          </div>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-300">
            <li v-for="(item, idx) in detail.explainability.strengths" :key="idx" class="leading-relaxed">
              • {{ item }}
            </li>
          </ul>
        </div>

        <div class="rounded-xl border border-amber-200/80 dark:border-amber-900/60 bg-white dark:bg-slate-900 p-5 shadow-sm">
          <div class="flex items-center gap-2 text-amber-700 dark:text-amber-400 font-semibold text-sm mb-3">
            <AlertTriangle class="h-4 w-4" />
            Site Limitations
          </div>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-300">
            <li v-for="(item, idx) in detail.explainability.limitations" :key="idx" class="leading-relaxed">
              • {{ item }}
            </li>
          </ul>
        </div>

        <div class="rounded-xl border border-blue-200/80 dark:border-blue-900/60 bg-white dark:bg-slate-900 p-5 shadow-sm">
          <div class="flex items-center gap-2 text-blue-700 dark:text-blue-400 font-semibold text-sm mb-3">
            <Lightbulb class="h-4 w-4" />
            Improvement Opportunities
          </div>
          <ul class="space-y-2 text-xs text-slate-600 dark:text-slate-300">
            <li v-for="(item, idx) in detail.explainability.improvement_opportunities" :key="idx" class="leading-relaxed">
              • {{ item }}
            </li>
          </ul>
        </div>
      </div>
    </template>
  </div>
</template>
