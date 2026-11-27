<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import L from "leaflet";
import "leaflet.markercluster";
import {
  ArrowRight,
  Copy,
  Filter,
  GitCompare,
  Layers,
  LocateFixed,
  RotateCcw,
  Search,
  Sliders,
  X,
} from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { SiteRecord } from "@/types/solar";

const router = useRouter();
const store = useSolarStore();

const mapContainer = ref<HTMLDivElement | null>(null);
let map: L.Map | null = null;
let markerLayer: L.LayerGroup | null = null;
let standardTile: L.TileLayer | null = null;
let satelliteTile: L.TileLayer | null = null;

const sites = ref<SiteRecord[]>([]);
const selectedSite = ref<SiteRecord | null>(null);
const loading = ref(true);
const error = ref<string | null>(null);
const basemap = ref<"standard" | "satellite">("standard");
const useClustering = ref(true);
const spatialMode = ref<string>("mysql_spatial_st_distance_sphere");
const copiedCoords = ref(false);

const regions = ref<string[]>([]);
const landTypes = ref<string[]>([]);

const filters = reactive({
  search: "",
  region: "",
  land_type: "",
  min_score: 0,
  max_score: 100,
});

const activeFilterCount = computed(() => {
  let c = 0;
  if (filters.search.trim()) c++;
  if (filters.region) c++;
  if (filters.land_type) c++;
  if (filters.min_score > 0 || filters.max_score < 100) c++;
  return c;
});

const legendItems = computed(() => {
  const counts = {
    Excellent: sites.value.filter((s) => s.category === "Excellent").length,
    Good: sites.value.filter((s) => s.category === "Good").length,
    Moderate: sites.value.filter((s) => s.category === "Moderate").length,
    Poor: sites.value.filter((s) => s.category === "Poor").length,
    "Very Poor": sites.value.filter((s) => s.category === "Very Poor").length,
  };
  return [
    { label: "Excellent (80–100)", color: "#10b981", count: counts.Excellent },
    { label: "Good (60–79)", color: "#3b82f6", count: counts.Good },
    { label: "Moderate (40–59)", color: "#eab308", count: counts.Moderate },
    { label: "Poor (20–39)", color: "#f97316", count: counts.Poor },
    { label: "Very Poor (0–19)", color: "#ef4444", count: counts["Very Poor"] },
  ];
});

function createSiteIcon(hexColor: string, score: number, isSelected = false) {
  const size = isSelected ? 34 : 28;
  const ring = isSelected ? "0 0 0 4px rgba(16, 185, 129, 0.35), 0 6px 14px rgba(15, 23, 42, 0.4)" : "0 3px 10px rgba(15, 23, 42, 0.35)";
  return L.divIcon({
    className: "solar-point-marker",
    html: `<div style="
      width: ${size}px;
      height: ${size}px;
      border-radius: 9999px;
      background: ${hexColor};
      border: 2.5px solid #ffffff;
      box-shadow: ${ring};
      display: flex;
      align-items: center;
      justify-content: center;
      color: #ffffff;
      font-size: ${isSelected ? 11 : 10}px;
      font-weight: 700;
      font-family: 'JetBrains Mono', Inter, sans-serif;
    ">${Math.round(score)}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -(size / 2)],
  });
}

function initMap() {
  if (!mapContainer.value || map) return;
  map = L.map(mapContainer.value, {
    center: [11.05, 77.2],
    zoom: 9,
    zoomControl: true,
  });

  standardTile = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19,
  });

  satelliteTile = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
      attribution: "Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics",
      maxZoom: 19,
    }
  );

  standardTile.addTo(map);
  renderMarkers();
}

function renderMarkers() {
  if (!map) return;
  if (markerLayer) {
    map.removeLayer(markerLayer);
    markerLayer = null;
  }

  const group: L.LayerGroup = useClustering.value
    ? (L as any).markerClusterGroup({
        maxClusterRadius: 42,
        spiderfyOnMaxZoom: true,
        showCoverageOnHover: false,
      })
    : L.layerGroup();

  for (const site of sites.value) {
    const isSel = selectedSite.value?.site_id === site.site_id;
    const marker = L.marker([site.latitude, site.longitude], {
      icon: createSiteIcon(site.category_hex, site.total_suitability_score, isSel),
    });

    const popupHtml = `
      <div style="min-width: 230px; font-family: Inter, sans-serif;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; margin-bottom:8px;">
          <div>
            <span style="font-size:10px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#64748b;">Rank #${site.rank}</span>
            <div style="font-size:13px; font-weight:700; color:#0f172a; line-height:1.25;">${site.site_name}</div>
          </div>
          <span style="background:${site.category_hex}; color:#fff; border-radius:999px; padding:2px 8px; font-size:11px; font-weight:700; font-family:'JetBrains Mono', monospace;">
            ${site.total_suitability_score.toFixed(1)}
          </span>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:4px 10px; font-size:11px; color:#475569; padding:8px 0; border-top:1px solid #f1f5f9; border-bottom:1px solid #f1f5f9;">
          <div><span style="color:#94a3b8;">Region:</span> <b>${site.region}</b></div>
          <div><span style="color:#94a3b8;">Land:</span> <b>${site.land_type}</b></div>
          <div><span style="color:#94a3b8;">Area:</span> <b>${(site.area_sqm / 1000).toFixed(0)}k m²</b></div>
          <div><span style="color:#94a3b8;">Irrad:</span> <b>${site.solar_irradiance_kwh} kWh</b></div>
        </div>
        <button
          id="popup-detail-${site.site_id}"
          style="margin-top:9px; width:100%; background:#059669; color:#fff; border:none; border-radius:8px; padding:7px 10px; font-size:11px; font-weight:600; cursor:pointer;"
        >
          Open Detailed Analysis &rarr;
        </button>
      </div>
    `;

    marker.bindPopup(popupHtml);
    marker.on("click", () => {
      selectedSite.value = site;
    });
    marker.on("popupopen", () => {
      const btn = document.getElementById(`popup-detail-${site.site_id}`);
      if (btn) {
        btn.onclick = () => router.push(`/sites/${site.site_id}`);
      }
    });

    group.addLayer(marker);
  }

  group.addTo(map);
  markerLayer = group;
}

function fitAllSites() {
  if (!map || sites.value.length === 0) return;
  const bounds = L.latLngBounds(sites.value.map((s) => [s.latitude, s.longitude] as [number, number]));
  map.fitBounds(bounds, { padding: [42, 42], maxZoom: 13 });
}

function switchBasemap(mode: "standard" | "satellite") {
  basemap.value = mode;
  if (!map || !standardTile || !satelliteTile) return;
  if (mode === "satellite") {
    if (map.hasLayer(standardTile)) map.removeLayer(standardTile);
    if (!map.hasLayer(satelliteTile)) satelliteTile.addTo(map);
  } else {
    if (map.hasLayer(satelliteTile)) map.removeLayer(satelliteTile);
    if (!map.hasLayer(standardTile)) standardTile.addTo(map);
  }
}

function focusSite(site: SiteRecord) {
  selectedSite.value = site;
  map?.setView([site.latitude, site.longitude], 12, { animate: true });
}

async function copyCoordinates(site: SiteRecord) {
  try {
    await navigator.clipboard.writeText(`${site.latitude.toFixed(6)}, ${site.longitude.toFixed(6)}`);
    copiedCoords.value = true;
    window.setTimeout(() => (copiedCoords.value = false), 1800);
  } catch {
    // Clipboard unavailable
  }
}

function addSiteToCompare(siteId: number) {
  if (!store.compareSiteIds.includes(siteId)) {
    store.toggleCompareSite(siteId);
  }
  router.push("/compare");
}

async function fetchFilterOptions() {
  try {
    const stats = await solarApi.getStatistics({ run_id: store.activeRunId });
    regions.value = stats.filter_options.regions;
    landTypes.value = stats.filter_options.land_types;
  } catch {
    // Non-fatal
  }
}

async function fetchMapSites(shouldFit = false) {
  loading.value = true;
  error.value = null;
  try {
    const res = await solarApi.getMapSites({
      search: filters.search,
      region: filters.region,
      land_type: filters.land_type,
      min_score: filters.min_score,
      max_score: filters.max_score,
      run_id: store.activeRunId,
    });
    sites.value = res.sites;
    spatialMode.value = res.spatial.spatial_mode;
    renderMarkers();
    if (shouldFit) fitAllSites();
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Failed to load geospatial sites.";
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.search = "";
  filters.region = "";
  filters.land_type = "";
  filters.min_score = 0;
  filters.max_score = 100;
  fetchMapSites(true);
}

const scoreSummary = computed(() => {
  if (sites.value.length === 0) return { avg: "0.0", excellent: 0 };
  const avg = sites.value.reduce((sum, s) => sum + s.total_suitability_score, 0) / sites.value.length;
  const excellent = sites.value.filter((s) => s.total_suitability_score >= 80).length;
  return { avg: avg.toFixed(1), excellent };
});

onMounted(async () => {
  initMap();
  await fetchFilterOptions();
  await fetchMapSites(true);
});

let searchDebounce: number | undefined;
watch(
  () => [filters.search, filters.region, filters.land_type, filters.min_score, filters.max_score],
  () => {
    window.clearTimeout(searchDebounce);
    searchDebounce = window.setTimeout(() => fetchMapSites(false), 220);
  }
);

watch(useClustering, () => renderMarkers());
watch(() => store.activeRunId, () => fetchMapSites(false));

onBeforeUnmount(() => {
  if (map) {
    map.remove();
    map = null;
  }
});
</script>

<template>
  <div class="space-y-4">
    <!-- Filter Control Header -->
    <div
      class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] space-y-3"
    >
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div class="lg:col-span-2">
          <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 dark:text-slate-400 mb-1.5">
            Search Site Name
          </label>
          <div class="relative">
            <Search class="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              v-model="filters.search"
              type="text"
              placeholder="e.g. Sulur, Udumalpet, Industrial..."
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
            />
          </div>
        </div>

        <div>
          <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 dark:text-slate-400 mb-1.5">
            Region
          </label>
          <select
            v-model="filters.region"
            class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
          >
            <option value="">All Regions</option>
            <option v-for="r in regions" :key="r" :value="r">{{ r }}</option>
          </select>
        </div>

        <div>
          <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 dark:text-slate-400 mb-1.5">
            Land Type
          </label>
          <select
            v-model="filters.land_type"
            class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
          >
            <option value="">All Land Types</option>
            <option v-for="lt in landTypes" :key="lt" :value="lt">{{ lt }}</option>
          </select>
        </div>

        <div>
          <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 dark:text-slate-400 mb-1.5">
            Score Range ({{ filters.min_score }}–{{ filters.max_score }})
          </label>
          <div class="flex items-center gap-1.5">
            <input
              v-model.number="filters.min_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-2.5 py-2 text-sm font-mono tabular-nums"
            />
            <span class="text-slate-400 text-xs">–</span>
            <input
              v-model.number="filters.max_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-2.5 py-2 text-sm font-mono tabular-nums"
            />
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            @click="resetFilters"
            class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            @click="fitAllSites"
            class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-slate-900 dark:bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 dark:hover:bg-emerald-700 transition-colors"
          >
            <LocateFixed class="h-3.5 w-3.5" />
            Fit All
          </button>
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 pt-2.5 border-t border-slate-100 dark:border-slate-800 text-xs">
        <div class="flex flex-wrap items-center gap-4 text-slate-600 dark:text-slate-300">
          <span class="inline-flex items-center gap-1.5">
            <Filter class="h-3.5 w-3.5 text-slate-400" />
            <strong class="font-mono text-slate-900 dark:text-white">{{ sites.length }}</strong> point markers
            <span v-if="activeFilterCount > 0" class="rounded-full bg-emerald-100 dark:bg-emerald-950 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
              {{ activeFilterCount }} active
            </span>
          </span>
          <span>
            Mean Score: <strong class="font-mono text-slate-900 dark:text-white">{{ scoreSummary.avg }}</strong>
          </span>
          <span>
            Excellent (80+): <strong class="font-mono text-emerald-600">{{ scoreSummary.excellent }}</strong>
          </span>
        </div>

        <span class="text-[11px] text-slate-400 font-mono">
          WGS84 Point Coordinates (CSV Ground Truth)
        </span>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      {{ error }}
    </div>

    <!-- Split GIS Viewport + Inspector -->
    <div class="grid grid-cols-1 xl:grid-cols-12 gap-4">
      <!-- Map Viewport -->
      <div
        class="xl:col-span-8 2xl:col-span-9 relative rounded-2xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm bg-white dark:bg-slate-900"
      >
        <div ref="mapContainer" class="h-[600px] lg:h-[calc(100vh-17.5rem)] min-h-[540px] w-full z-10"></div>

        <!-- Floating Top-Right GIS Map Controls -->
        <div class="absolute top-3.5 right-3.5 z-[400] flex flex-wrap items-center gap-2">
          <button
            @click="useClustering = !useClustering"
            :class="
              useClustering
                ? 'bg-emerald-600 text-white border-emerald-500'
                : 'bg-white/95 dark:bg-slate-900/95 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700'
            "
            class="inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold shadow-md backdrop-blur-md transition-colors"
          >
            <Sliders class="h-3.5 w-3.5" />
            Cluster: {{ useClustering ? "On" : "Off" }}
          </button>

          <div
            class="inline-flex rounded-xl border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md p-0.5 shadow-md"
          >
            <button
              @click="switchBasemap('standard')"
              :class="basemap === 'standard' ? 'bg-slate-900 text-white dark:bg-emerald-600' : 'text-slate-600 dark:text-slate-300'"
              class="rounded-lg px-2.5 py-1 text-xs font-semibold inline-flex items-center gap-1 transition-colors"
            >
              <Layers class="h-3.5 w-3.5" />
              Street
            </button>
            <button
              @click="switchBasemap('satellite')"
              :class="basemap === 'satellite' ? 'bg-slate-900 text-white dark:bg-emerald-600' : 'text-slate-600 dark:text-slate-300'"
              class="rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors"
            >
              Satellite
            </button>
          </div>

          <button
            @click="fitAllSites"
            title="Fit all filtered sites"
            class="inline-flex items-center gap-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md px-2.5 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 shadow-md hover:bg-slate-50"
          >
            <LocateFixed class="h-3.5 w-3.5" />
          </button>
        </div>

        <!-- Floating Bottom-Left Interactive Legend -->
        <div
          class="absolute bottom-4 left-4 z-[400] rounded-xl bg-white/95 dark:bg-slate-900/95 backdrop-blur-md border border-slate-200/90 dark:border-slate-700 px-3.5 py-3 shadow-lg min-w-[195px]"
        >
          <p class="text-[10px] font-bold uppercase tracking-[0.1em] text-slate-500 dark:text-slate-400 mb-2">
            Suitability Tiers
          </p>
          <div class="space-y-1.5">
            <div
              v-for="item in legendItems"
              :key="item.label"
              class="flex items-center justify-between gap-4 text-xs"
            >
              <span class="inline-flex items-center gap-2 text-slate-700 dark:text-slate-200">
                <span
                  class="h-2.5 w-2.5 rounded-full border border-white shadow-xs shrink-0"
                  :style="{ backgroundColor: item.color }"
                ></span>
                <span>{{ item.label }}</span>
              </span>
              <span class="font-mono text-[11px] font-semibold text-slate-400">{{ item.count }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Right Side Inspector Panel -->
      <div
        class="xl:col-span-4 2xl:col-span-3 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm flex flex-col h-[600px] lg:h-[calc(100vh-17.5rem)] min-h-[540px] overflow-hidden"
      >
        <div class="p-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">
              {{ selectedSite ? "Site Telemetry Inspector" : "Candidate Sites" }}
            </h3>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              {{ selectedSite ? "Selected GIS location" : `${sites.length} ranked locations` }}
            </p>
          </div>
          <button
            v-if="selectedSite"
            @click="selectedSite = null"
            class="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700"
            title="Clear selection"
          >
            <X class="h-4 w-4" />
          </button>
        </div>

        <!-- Selected Site Quick Inspector Card -->
        <div
          v-if="selectedSite"
          class="p-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 space-y-3"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <span class="font-mono text-[10px] font-bold uppercase tracking-wider text-emerald-600">
                Rank #{{ selectedSite.rank }} · ID #{{ selectedSite.site_id }}
              </span>
              <p class="text-sm font-bold text-slate-900 dark:text-white leading-snug">
                {{ selectedSite.site_name }}
              </p>
              <p class="text-xs text-slate-500 dark:text-slate-400">
                {{ selectedSite.region }} · {{ selectedSite.land_type }}
              </p>
            </div>
            <ScoreBadge :category="selectedSite.category" :score="selectedSite.total_suitability_score" />
          </div>

          <button
            @click="copyCoordinates(selectedSite)"
            class="w-full flex items-center justify-between rounded-lg bg-white dark:bg-slate-900 px-3 py-1.5 border border-slate-200/80 dark:border-slate-700 text-[11px] font-mono text-slate-600 dark:text-slate-300 hover:border-emerald-400 transition-colors"
          >
            <span>{{ selectedSite.latitude.toFixed(5) }}, {{ selectedSite.longitude.toFixed(5) }}</span>
            <span class="inline-flex items-center gap-1 text-emerald-600 font-sans font-semibold">
              <Copy class="h-3 w-3" />
              {{ copiedCoords ? "Copied" : "Copy" }}
            </span>
          </button>

          <div class="grid grid-cols-2 gap-2 text-xs">
            <div class="rounded-lg bg-white dark:bg-slate-900 p-2.5 border border-slate-200/70 dark:border-slate-700">
              <span class="text-[10px] uppercase tracking-wider text-slate-400 block">Irradiance</span>
              <span class="font-mono font-bold">{{ selectedSite.solar_irradiance_kwh }} kWh/m²/d</span>
            </div>
            <div class="rounded-lg bg-white dark:bg-slate-900 p-2.5 border border-slate-200/70 dark:border-slate-700">
              <span class="text-[10px] uppercase tracking-wider text-slate-400 block">Area / Cap</span>
              <span class="font-mono font-bold">{{ (selectedSite.area_sqm / 1000).toFixed(0) }}k m² · {{ selectedSite.estimated_capacity_mw }} MW</span>
            </div>
            <div class="rounded-lg bg-white dark:bg-slate-900 p-2.5 border border-slate-200/70 dark:border-slate-700">
              <span class="text-[10px] uppercase tracking-wider text-slate-400 block">Grid / Road</span>
              <span class="font-mono font-bold">{{ selectedSite.grid_distance_km }} / {{ selectedSite.road_distance_km }} km</span>
            </div>
            <div class="rounded-lg bg-white dark:bg-slate-900 p-2.5 border border-slate-200/70 dark:border-slate-700">
              <span class="text-[10px] uppercase tracking-wider text-slate-400 block">Slope / Elev</span>
              <span class="font-mono font-bold">{{ selectedSite.slope_degrees }}° / {{ selectedSite.elevation_m }}m</span>
            </div>
          </div>

          <div class="flex gap-2">
            <button
              @click="router.push(`/sites/${selectedSite.site_id}`)"
              class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700 transition-colors"
            >
              Full Analysis
              <ArrowRight class="h-3.5 w-3.5" />
            </button>
            <button
              @click="addSiteToCompare(selectedSite.site_id)"
              class="inline-flex items-center justify-center gap-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
              title="Add to Site Comparison"
            >
              <GitCompare class="h-3.5 w-3.5 text-emerald-600" />
            </button>
          </div>
        </div>

        <!-- Ranked Site List -->
        <div class="flex-1 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
          <button
            v-for="site in sites"
            :key="site.site_id"
            @click="focusSite(site)"
            :class="
              selectedSite?.site_id === site.site_id
                ? 'bg-emerald-50/70 dark:bg-emerald-950/30 border-l-2 border-emerald-500'
                : 'hover:bg-slate-50 dark:hover:bg-slate-800/50 border-l-2 border-transparent'
            "
            class="w-full text-left px-4 py-2.5 flex items-center justify-between gap-2 transition-colors"
          >
            <div class="min-w-0">
              <p class="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                <span class="font-mono text-slate-400 mr-1">#{{ site.rank }}</span>
                {{ site.site_name }}
              </p>
              <p class="text-[11px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
                {{ site.land_type }} · {{ site.solar_irradiance_kwh }} kWh · {{ (site.area_sqm / 1000).toFixed(0) }}k m²
              </p>
            </div>
            <span
              class="shrink-0 font-mono text-[11px] font-bold px-2 py-0.5 rounded-full text-white shadow-xs"
              :style="{ backgroundColor: site.category_hex }"
            >
              {{ site.total_suitability_score.toFixed(1) }}
            </span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
