<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import { AlertCircle, CheckCircle2, Database, Search, Upload } from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { ImportReportResponse, SiteRecord } from "@/types/solar";

const store = useSolarStore();

const sites = ref<SiteRecord[]>([]);
const totalCount = ref(0);
const loading = ref(true);
const uploading = ref(false);
const uploadReport = ref<ImportReportResponse | null>(null);
const uploadError = ref<string | null>(null);
const selectedFile = ref<File | null>(null);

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
      <div class="lg:col-span-2 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-4">
        <div class="flex items-start justify-between gap-2">
          <div>
            <h2 class="text-base font-semibold text-slate-900 dark:text-white">Validated CSV Dataset Import</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400">
              Upload new candidate solar sites. Validates schema, coordinates, numeric bounds, and prevents duplicates.
            </p>
          </div>
          <Upload class="h-5 w-5 text-emerald-600 shrink-0" />
        </div>

        <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <input
            type="file"
            accept=".csv"
            @change="handleFileChange"
            class="flex-1 text-xs text-slate-600 dark:text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 dark:file:bg-slate-800 file:px-3 file:py-2 file:text-xs file:font-semibold"
          />
          <button
            @click="submitUpload"
            :disabled="!selectedFile || uploading"
            class="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <Upload class="h-3.5 w-3.5" />
            {{ uploading ? "Importing..." : "Import CSV" }}
          </button>
        </div>

        <div v-if="uploadError" class="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 flex items-center gap-2">
          <AlertCircle class="h-4 w-4 shrink-0" />
          <span>{{ uploadError }}</span>
        </div>

        <div v-if="uploadReport" class="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-900 space-y-1">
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

      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm flex flex-col justify-between">
        <div>
          <div class="flex items-center gap-2 text-slate-900 dark:text-white font-semibold text-sm">
            <Database class="h-4 w-4 text-emerald-600" />
            PostgreSQL Storage Status
          </div>
          <p class="mt-2 text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Active dataset records are persisted in PostgreSQL with full transaction safety, check constraints, and weight-snapshot history.
          </p>
        </div>
        <div class="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 space-y-1.5 text-xs font-mono">
          <div class="flex justify-between">
            <span class="text-slate-500">Total Sites:</span>
            <span class="font-bold">{{ totalCount }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-500">Spatial Engine:</span>
            <span class="text-emerald-600 font-semibold">
              {{ store.spatialMode === "postgis_geography" ? "PostGIS" : "PG + Haversine" }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Full Dataset Table -->
    <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden">
      <div class="p-4 border-b border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-slate-900 dark:text-white">
          Site Inventory & Telemetry ({{ totalCount }} records)
        </h3>
        <div class="relative w-full sm:w-72">
          <Search class="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            v-model="query.search"
            type="text"
            placeholder="Search site name or region..."
            class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 pl-9 pr-3 py-1.5 text-xs"
          />
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase text-slate-500">
            <tr>
              <th @click="toggleSort('site_id')" class="px-4 py-3 cursor-pointer hover:text-slate-900">ID</th>
              <th @click="toggleSort('site_name')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Site Name</th>
              <th @click="toggleSort('region')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Region</th>
              <th @click="toggleSort('land_type')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Land Type</th>
              <th @click="toggleSort('area_sqm')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Area (m²)</th>
              <th @click="toggleSort('solar_irradiance_kwh')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Irradiance</th>
              <th @click="toggleSort('grid_distance_km')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Grid</th>
              <th @click="toggleSort('slope_degrees')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Slope</th>
              <th @click="toggleSort('total_suitability_score')" class="px-4 py-3 cursor-pointer hover:text-slate-900">Score</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
            <tr v-for="s in sites" :key="s.site_id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
              <td class="px-4 py-2.5 font-mono text-slate-500">{{ s.site_id }}</td>
              <td class="px-4 py-2.5 font-medium">
                <RouterLink :to="`/sites/${s.site_id}`" class="text-slate-900 dark:text-white hover:underline">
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
      <div class="px-4 py-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
        <span class="text-slate-500">
          Showing {{ Math.min(totalCount, query.offset + 1) }}–{{ Math.min(totalCount, query.offset + query.limit) }} of {{ totalCount }}
        </span>
        <div class="flex gap-2">
          <button
            :disabled="query.offset === 0"
            @click="query.offset = Math.max(0, query.offset - query.limit); loadTable()"
            class="rounded border border-slate-200 dark:border-slate-700 px-3 py-1 font-medium disabled:opacity-40"
          >
            Previous
          </button>
          <button
            :disabled="query.offset + query.limit >= totalCount"
            @click="query.offset += query.limit; loadTable()"
            class="rounded border border-slate-200 dark:border-slate-700 px-3 py-1 font-medium disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
