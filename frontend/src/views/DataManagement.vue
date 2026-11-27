<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Search,
  Upload,
} from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { ImportReportResponse, SiteRecord } from "@/types/solar";

const store = useSolarStore();

const sites = ref<SiteRecord[]>([]);
const totalCount = ref(0);
const loading = ref(true);
const uploading = ref(false);
const isDragging = ref(false);
const uploadReport = ref<ImportReportResponse | null>(null);
const uploadError = ref<string | null>(null);
const selectedFile = ref<File | null>(null);

const expectedColumns = [
  "site_name",
  "latitude",
  "longitude",
  "area_sqm",
  "solar_irradiance_kwh",
  "grid_distance_km",
  "slope_degrees",
  "road_distance_km",
  "elevation_m",
  "land_type",
  "region",
];

const query = reactive({
  search: "",
  sort_by: "site_id",
  order: "asc" as "asc" | "desc",
  limit: 15,
  offset: 0,
});

async function loadTable() {
  loading.value = true;
  try {
    const res = await solarApi.getSites({
      ...query,
      run_id: store.activeRunId,
    });
    sites.value = res.results;
    totalCount.value = res.total_count;
  } finally {
    loading.value = false;
  }
}

function toggleSort(field: string) {
  if (query.sort_by === field) {
    query.order = query.order === "asc" ? "desc" : "asc";
  } else {
    query.sort_by = field;
    query.order = "desc";
  }
  query.offset = 0;
  loadTable();
}

function handleFileChange(event: Event) {
  const target = event.target as HTMLInputElement;
  selectedFile.value = target.files?.[0] ?? null;
  uploadError.value = null;
  uploadReport.value = null;
}

function handleDrop(event: DragEvent) {
  isDragging.value = false;
  const file = event.dataTransfer?.files?.[0] ?? null;
  if (file) {
    selectedFile.value = file;
    uploadError.value = null;
    uploadReport.value = null;
  }
}

async function submitUpload() {
  if (!selectedFile.value) return;
  uploading.value = true;
  uploadError.value = null;
  uploadReport.value = null;
  try {
    uploadReport.value = await solarApi.importCsv(selectedFile.value, true);
    await store.refreshGlobalState();
    await loadTable();
  } catch (err: any) {
    uploadError.value = err?.response?.data?.message || "CSV upload validation failed.";
  } finally {
    uploading.value = false;
  }
}

onMounted(loadTable);
watch(() => [query.search, store.activeRunId], () => {
  query.offset = 0;
  loadTable();
});
</script>

<template>
  <div class="space-y-6">
    <!-- CSV Ingestion & Database Diagnostics -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <div
        class="lg:col-span-2 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] space-y-4"
      >
        <div class="flex items-start justify-between gap-2">
          <div>
            <h2 class="font-display text-base font-bold text-slate-900 dark:text-white">Validated CSV Dataset Import</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Upload candidate solar sites. Validates schema, WGS84 coordinates, numeric bounds, and deduplicates automatically.
            </p>
          </div>
          <Upload class="h-5 w-5 text-emerald-600 shrink-0" />
        </div>

        <!-- Drag & Drop Dropzone -->
        <div
          @dragover.prevent="isDragging = true"
          @dragleave.prevent="isDragging = false"
          @drop.prevent="handleDrop"
          :class="
            isDragging
              ? 'border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/30'
              : 'border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/40'
          "
          class="rounded-xl border-2 border-dashed p-4 transition-colors flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3"
        >
          <div class="flex items-center gap-3 min-w-0">
            <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shrink-0">
              <FileSpreadsheet class="h-5 w-5 text-emerald-600" />
            </div>
            <div class="min-w-0">
              <p class="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                {{ selectedFile ? selectedFile.name : "Drop a .csv file here or browse from disk" }}
              </p>
              <p class="text-[11px] text-slate-400 mt-0.5">
                {{ selectedFile ? `${(selectedFile.size / 1024).toFixed(1)} KB ready to validate` : "Idempotent import — existing sites are automatically skipped" }}
              </p>
            </div>
          </div>

          <div class="flex items-center gap-2 shrink-0 w-full sm:w-auto">
            <label
              class="flex-1 sm:flex-initial text-center cursor-pointer rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
            >
              Browse CSV
              <input type="file" accept=".csv" @change="handleFileChange" class="hidden" />
            </label>
            <button
              @click="submitUpload"
              :disabled="!selectedFile || uploading"
              class="flex-1 sm:flex-initial inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50 transition-colors"
            >
              <Upload class="h-3.5 w-3.5" />
              {{ uploading ? "Importing..." : "Import CSV" }}
            </button>
          </div>
        </div>

        <!-- Required Schema Chips -->
        <div class="flex flex-wrap items-center gap-1.5">
          <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 mr-1">Required Columns:</span>
          <span
            v-for="col in expectedColumns"
            :key="col"
            class="rounded bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-600 dark:text-slate-300"
          >
            {{ col }}
          </span>
        </div>

        <div v-if="uploadError" class="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700 flex items-center gap-2">
          <AlertCircle class="h-4 w-4 shrink-0" />
          <span>{{ uploadError }}</span>
        </div>

        <div v-if="uploadReport" class="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-900 space-y-1">
          <div class="flex items-center gap-2 font-semibold">
            <CheckCircle2 class="h-4 w-4 text-emerald-600" />
            <span>
              Processed {{ uploadReport.total_rows }} rows: {{ uploadReport.imported_count }} imported,
              {{ uploadReport.duplicate_count }} duplicates skipped, {{ uploadReport.rejected_count }} rejected.
            </span>
          </div>
          <ul v-if="uploadReport.errors.length > 0" class="list-disc pl-5 text-amber-800">
            <li v-for="err in uploadReport.errors.slice(0, 5)" :key="err.row">Row {{ err.row }}: {{ err.error }}</li>
          </ul>
        </div>
      </div>

      <!-- MySQL Status Card -->
      <div
        class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] flex flex-col justify-between"
      >
        <div>
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2 text-slate-900 dark:text-white font-display font-bold text-sm">
              <Database class="h-4 w-4 text-emerald-600" />
              MySQL 8 Storage
            </div>
            <span class="inline-flex items-center gap-1 rounded-full bg-emerald-50 dark:bg-emerald-950/60 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
              <span class="h-1.5 w-1.5 rounded-full bg-emerald-500"></span>
              Connected
            </span>
          </div>
          <p class="mt-2.5 text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            All candidate sites, parameter weights, and historical suitability analysis runs are persisted in MySQL 8 with check constraints and atomic transactions.
          </p>
        </div>
        <div class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 space-y-2 text-xs font-mono">
          <div class="flex justify-between">
            <span class="text-slate-500">Total Sites:</span>
            <span class="font-bold text-slate-900 dark:text-white">{{ totalCount }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-500">Analysis Runs:</span>
            <span class="font-bold text-slate-900 dark:text-white">{{ store.historyRuns.length }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-500">Spatial Engine:</span>
            <span class="text-emerald-600 font-semibold">
              {{ store.spatialMode === "mysql_spatial_st_distance_sphere" ? "MySQL Spatial" : "Haversine" }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Full Dataset Table -->
    <div
      class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
    >
      <div class="p-4 sm:p-5 border-b border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">
            Site Inventory & Telemetry ({{ totalCount }} records)
          </h3>
          <p class="text-xs text-slate-500 dark:text-slate-400">Click column headers to sort across all sites</p>
        </div>
        <div class="relative w-full sm:w-72">
          <Search class="h-4 w-4 text-slate-400 absolute left-3 top-2" />
          <input
            v-model="query.search"
            type="text"
            placeholder="Search site name or region..."
            class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 pl-9 pr-3 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
          />
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500">
            <tr>
              <th
                v-for="col in [
                  { key: 'site_id', label: 'ID' },
                  { key: 'site_name', label: 'Site Name' },
                  { key: 'region', label: 'Region' },
                  { key: 'land_type', label: 'Land Type' },
                  { key: 'area_sqm', label: 'Area (m²)' },
                  { key: 'solar_irradiance_kwh', label: 'Irradiance' },
                  { key: 'grid_distance_km', label: 'Grid' },
                  { key: 'slope_degrees', label: 'Slope' },
                  { key: 'total_suitability_score', label: 'Score' },
                ]"
                :key="col.key"
                @click="toggleSort(col.key)"
                class="px-4 py-3 cursor-pointer select-none hover:text-slate-900 dark:hover:text-white transition-colors"
              >
                <span class="inline-flex items-center gap-1">
                  {{ col.label }}
                  <template v-if="query.sort_by === col.key">
                    <ArrowUp v-if="query.order === 'asc'" class="h-3 w-3 text-emerald-600" />
                    <ArrowDown v-else class="h-3 w-3 text-emerald-600" />
                  </template>
                </span>
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
            <tr v-for="s in sites" :key="s.site_id" class="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
              <td class="px-4 py-2.5 font-mono text-slate-500">{{ s.site_id }}</td>
              <td class="px-4 py-2.5 font-semibold">
                <RouterLink :to="`/sites/${s.site_id}`" class="text-slate-900 dark:text-white hover:text-emerald-600 hover:underline">
                  {{ s.site_name }}
                </RouterLink>
              </td>
              <td class="px-4 py-2.5">{{ s.region }}</td>
              <td class="px-4 py-2.5">{{ s.land_type }}</td>
              <td class="px-4 py-2.5 font-mono">{{ s.area_sqm.toLocaleString() }}</td>
              <td class="px-4 py-2.5 font-mono">{{ s.solar_irradiance_kwh }}</td>
              <td class="px-4 py-2.5 font-mono">{{ s.grid_distance_km }} km</td>
              <td class="px-4 py-2.5 font-mono">{{ s.slope_degrees }}°</td>
              <td class="px-4 py-2.5"><ScoreBadge :category="s.category" :score="s.total_suitability_score" /></td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      <div class="px-5 py-3.5 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
        <span class="text-slate-500 font-mono">
          Showing {{ Math.min(totalCount, query.offset + 1) }}–{{ Math.min(totalCount, query.offset + query.limit) }} of {{ totalCount }}
        </span>
        <div class="flex gap-2">
          <button
            :disabled="query.offset === 0"
            @click="query.offset = Math.max(0, query.offset - query.limit); loadTable()"
            class="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            Previous
          </button>
          <button
            :disabled="query.offset + query.limit >= totalCount"
            @click="query.offset += query.limit; loadTable()"
            class="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
