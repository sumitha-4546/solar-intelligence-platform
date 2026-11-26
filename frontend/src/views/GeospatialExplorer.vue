<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import L from "leaflet";
import "leaflet.markercluster";
import { Layers, LocateFixed, RotateCcw, Search, Sliders } from "lucide-vue-next";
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
const spatialMode = ref<string>("postgresql_haversine_fallback");

const regions = ref<string[]>([]);
const landTypes = ref<string[]>([]);

const filters = reactive({
  search: "",
  region: "",
  land_type: "",
  min_score: 0,
  max_score: 100,
});

const legendItems = [
  { label: "Excellent (80–100)", color: "#10b981" },
  { label: "Good (60–79)", color: "#3b82f6" },
  { label: "Moderate (40–59)", color: "#eab308" },
  { label: "Poor (20–39)", color: "#f97316" },
  { label: "Very Poor (0–19)", color: "#ef4444" },
];

function createSiteIcon(hexColor: string, score: number) {
  return L.divIcon({
    className: "solar-point-marker",
    html: `<div style="
      width: 28px;
      height: 28px;
      border-radius: 9999px;
      background: ${hexColor};
      border: 2.5px solid #ffffff;
      box-shadow: 0 3px 10px rgba(15, 23, 42, 0.35);
      display: flex;
      align-items: center;
      justify-content: center;
      color: #ffffff;
      font-size: 10px;
      font-weight: 700;
      font-family: Inter, sans-serif;
    ">${Math.round(score)}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -14],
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
    const marker = L.marker([site.latitude, site.longitude], {
      icon: createSiteIcon(site.category_hex, site.total_suitability_score),
    });

    const popupHtml = `
      <div style="min-width: 215px; font-family: Inter, sans-serif;">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
          <strong style="font-size:13px; color:#0f172a;">${site.site_name}</strong>
          <span style="background:${site.category_hex}; color:#fff; border-radius:999px; padding:2px 8px; font-size:11px; font-weight:700;">
            ${site.total_suitability_score.toFixed(1)}
          </span>
        </div>
        <div style="font-size:11px; color:#475569; line-height:1.5;">
          <div><b>Category:</b> ${site.category} (Rank #${site.rank})</div>
          <div><b>Region:</b> ${site.region}</div>
          <div><b>Land Type:</b> ${site.land_type}</div>
          <div><b>Coordinates:</b> ${site.latitude.toFixed(4)}, ${site.longitude.toFixed(4)}</div>
          <div><b>Area:</b> ${site.area_sqm.toLocaleString()} m² (~${site.estimated_capacity_mw} MW)</div>
        </div>
        <button
          id="popup-detail-${site.site_id}"
          style="margin-top:8px; width:100%; background:#059669; color:#fff; border:none; border-radius:6px; padding:6px 10px; font-size:11px; font-weight:600; cursor:pointer;"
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
  map.fitBounds(bounds, { padding: [36, 36], maxZoom: 13 });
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
  if (sites.value.length === 0) return { avg: 0, excellent: 0 };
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
    <!-- Filter Toolbar -->
    <div
      class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3"
    >
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div class="lg:col-span-2">
          <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
            Search Site Name
          </label>
          <div class="relative">
            <Search class="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              v-model="filters.search"
              type="text"
              placeholder="e.g. Sulur, Udumalpet, Industrial..."
              class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Region</label>
          <select
            v-model="filters.region"
            class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
          >
            <option value="">All Regions</option>
            <option v-for="r in regions" :key="r" :value="r">{{ r }}</option>
          </select>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Land Type</label>
          <select
            v-model="filters.land_type"
            class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
          >
            <option value="">All Land Types</option>
            <option v-for="lt in landTypes" :key="lt" :value="lt">{{ lt }}</option>
          </select>
        </div>

        <div>
          <label class="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">
            Score Range ({{ filters.min_score }} – {{ filters.max_score }})
          </label>
          <div class="flex items-center gap-2">
            <input
              v-model.number="filters.min_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-2 text-sm font-mono tabular-nums"
            />
            <span class="text-slate-400 text-xs">to</span>
            <input
              v-model.number="filters.max_score"
              type="number"
              min="0"
              max="100"
              class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-2 text-sm font-mono tabular-nums"
            />
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            @click="resetFilters"
            class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            @click="fitAllSites"
            class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-900 dark:bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 dark:hover:bg-emerald-700"
          >
            <LocateFixed class="h-3.5 w-3.5" />
            Fit All
          </button>
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
        <div class="flex items-center gap-4 text-slate-600 dark:text-slate-300">
          <span>
            Showing <strong class="font-mono">{{ sites.length }}</strong> site point markers
          </span>
          <span>
            Filtered Avg: <strong class="font-mono">{{ scoreSummary.avg }}</strong>
          </span>
          <span>
            Excellent (80+): <strong class="font-mono text-emerald-600">{{ scoreSummary.excellent }}</strong>
          </span>
        </div>

        <div class="flex items-center gap-2">
          <button
            @click="useClustering = !useClustering"
            :class="
              useClustering
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800'
                : 'bg-slate-50 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700'
            "
            class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-medium"
          >
            <Sliders class="h-3.5 w-3.5" />
            Cluster Markers: {{ useClustering ? "On" : "Off" }}
          </button>

          <div class="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
            <button
              @click="switchBasemap('standard')"
              :class="basemap === 'standard' ? 'bg-slate-900 text-white' : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300'"
              class="px-2.5 py-1 font-medium inline-flex items-center gap-1"
            >
              <Layers class="h-3.5 w-3.5" />
              Standard
            </button>
            <button
              @click="switchBasemap('satellite')"
              :class="basemap === 'satellite' ? 'bg-slate-900 text-white' : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300'"
              class="px-2.5 py-1 font-medium"
            >
              Satellite
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      {{ error }}
    </div>

    <!-- Map + Inspector Grid -->
    <div class="grid grid-cols-1 xl:grid-cols-4 gap-4">
      <div class="xl:col-span-3 relative rounded-xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm bg-white dark:bg-slate-900">
        <div ref="mapContainer" class="h-[560px] w-full z-10"></div>

        <!-- Legend Overlay -->
        <div
          class="absolute bottom-4 left-4 z-[400] rounded-lg bg-white/95 dark:bg-slate-900/95 backdrop-blur border border-slate-200 dark:border-slate-700 p-3 shadow-md"
        >
          <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
            Suitability Legend
          </p>
          <div class="space-y-1.5">
            <div v-for="item in legendItems" :key="item.label" class="flex items-center gap-2 text-xs">
              <span
                class="h-3 w-3 rounded-full border border-white shadow-sm shrink-0"
                :style="{ backgroundColor: item.color }"
              ></span>
              <span class="text-slate-700 dark:text-slate-200">{{ item.label }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Right Side Site Inspector / Ranked List -->
      <div
        class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm flex flex-col h-[560px]"
      >
        <div class="p-4 border-b border-slate-100 dark:border-slate-800">
          <h3 class="text-sm font-semibold text-slate-900 dark:text-white">
            {{ selectedSite ? "Selected Site Telemetry" : "Filtered Candidate Sites" }}
          </h3>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            {{ selectedSite ? "Click below to inspect full scoring breakdown" : "Click a marker or site row to inspect" }}
          </p>
        </div>

        <div v-if="selectedSite" class="p-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 space-y-3">
          <div class="flex items-start justify-between gap-2">
            <div>
              <p class="text-sm font-bold text-slate-900 dark:text-white">{{ selectedSite.site_name }}</p>
              <p class="text-xs text-slate-500 dark:text-slate-400">
                {{ selectedSite.region }} · {{ selectedSite.land_type }}
              </p>
            </div>
            <ScoreBadge :category="selectedSite.category" :score="selectedSite.total_suitability_score" />
          </div>
          <div class="grid grid-cols-2 gap-2 text-xs">
            <div class="rounded bg-white dark:bg-slate-900 p-2 border border-slate-200/70 dark:border-slate-700">
              <span class="text-slate-400 block">Irradiance</span>
              <span class="font-mono font-semibold">{{ selectedSite.solar_irradiance_kwh }} kWh/m²/d</span>
            </div>
            <div class="rounded bg-white dark:bg-slate-900 p-2 border border-slate-200/70 dark:border-slate-700">
              <span class="text-slate-400 block">Area</span>
              <span class="font-mono font-semibold">{{ selectedSite.area_sqm.toLocaleString() }} m²</span>
            </div>
            <div class="rounded bg-white dark:bg-slate-900 p-2 border border-slate-200/70 dark:border-slate-700">
              <span class="text-slate-400 block">Grid / Road</span>
              <span class="font-mono font-semibold">{{ selectedSite.grid_distance_km }} / {{ selectedSite.road_distance_km }} km</span>
            </div>
            <div class="rounded bg-white dark:bg-slate-900 p-2 border border-slate-200/70 dark:border-slate-700">
              <span class="text-slate-400 block">Slope / Elev</span>
              <span class="font-mono font-semibold">{{ selectedSite.slope_degrees }}° / {{ selectedSite.elevation_m }}m</span>
            </div>
          </div>
          <div class="flex gap-2">
            <button
              @click="router.push(`/sites/${selectedSite.site_id}`)"
              class="flex-1 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              Open Full Analysis
            </button>
            <button
              @click="selectedSite = null"
              class="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-2 text-xs font-medium text-slate-600 dark:text-slate-300"
            >
              Back
            </button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
          <button
            v-for="site in sites"
            :key="site.site_id"
            @click="
              selectedSite = site;
              map?.setView([site.latitude, site.longitude], 12);
            "
            class="w-full text-left px-4 py-2.5 hover:bg-slate-50 dark:hover:bg-slate-800/60 flex items-center justify-between gap-2 transition-colors"
          >
            <div class="min-w-0">
              <p class="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                #{{ site.rank }} {{ site.site_name }}
              </p>
              <p class="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                {{ site.land_type }} · {{ site.latitude.toFixed(3) }}, {{ site.longitude.toFixed(3) }}
              </p>
            </div>
            <span
              class="shrink-0 font-mono text-xs font-bold px-2 py-0.5 rounded-full text-white"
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
