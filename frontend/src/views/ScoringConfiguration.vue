<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { RouterLink } from "vue-router";
import {
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Eye,
  History,
  Play,
  RotateCcw,
  Scale,
  Search,
} from "lucide-vue-next";
import ScoreBadge from "@/components/ScoreBadge.vue";
import { solarApi } from "@/services/api";
import { useSolarStore } from "@/stores/solarStore";
import type { AnalyzeResponse, ScoringWeights } from "@/types/solar";

const store = useSolarStore();

const weightsPct = reactive({
  solar: 35,
  area: 25,
  grid: 20,
  slope: 15,
  infrastructure: 5,
});

const runName = ref("Custom Weight Scenario");
const rankingSearch = ref("");
const loading = ref(false);
const error = ref<string | null>(null);
const successMsg = ref<string | null>(null);
const previewResult = ref<AnalyzeResponse | null>(null);

const parameterMeta: Array<{ key: keyof ScoringWeights; label: string; desc: string; barColor: string; accentClass: string }> = [
  { key: "solar", label: "Solar Irradiance", desc: "Daily kWh/m²/day potential (Default 35%)", barColor: "bg-amber-400", accentClass: "accent-amber-500" },
  { key: "area", label: "Available Land Area", desc: "Parcel capacity in m² (Default 25%)", barColor: "bg-emerald-500", accentClass: "accent-emerald-600" },
  { key: "grid", label: "Grid Distance", desc: "Proximity to power grid in km (Default 20%)", barColor: "bg-blue-500", accentClass: "accent-blue-600" },
  { key: "slope", label: "Terrain Slope", desc: "Site flatness in degrees (Default 15%)", barColor: "bg-violet-500", accentClass: "accent-violet-600" },
  { key: "infrastructure", label: "Infrastructure Proximity", desc: "Road access distance in km (Default 5%)", barColor: "bg-cyan-500", accentClass: "accent-cyan-600" },
];

const totalPct = computed(() =>
  Math.round((weightsPct.solar + weightsPct.area + weightsPct.grid + weightsPct.slope + weightsPct.infrastructure) * 100) / 100
);

const isWeightValid = computed(() => Math.abs(totalPct.value - 100) <= 0.05);

const filteredRankings = computed(() => {
  const rows = previewResult.value?.rankings ?? [];
  const q = rankingSearch.value.trim().toLowerCase();
  if (!q) return rows;
  return rows.filter(
    (r) => r.site_name.toLowerCase().includes(q) || r.land_type.toLowerCase().includes(q)
  );
});

function toDecimalWeights(): ScoringWeights {
  return {
    solar: Math.round(weightsPct.solar * 100) / 10000,
    area: Math.round(weightsPct.area * 100) / 10000,
    grid: Math.round(weightsPct.grid * 100) / 10000,
    slope: Math.round(weightsPct.slope * 100) / 10000,
    infrastructure: Math.round(weightsPct.infrastructure * 100) / 10000,
  };
}

function normalizeToHundred() {
  const current = totalPct.value;
  if (current <= 0) {
    resetToDefault();
    return;
  }
  const s = Math.round((weightsPct.solar / current) * 100);
  const a = Math.round((weightsPct.area / current) * 100);
  const g = Math.round((weightsPct.grid / current) * 100);
  const sl = Math.round((weightsPct.slope / current) * 100);
  const inf = Math.max(0, 100 - (s + a + g + sl));
  weightsPct.solar = s;
  weightsPct.area = a;
  weightsPct.grid = g;
  weightsPct.slope = sl;
  weightsPct.infrastructure = inf;
  runPreview();
}

function applyPreset(w: ScoringWeights, label: string) {
  weightsPct.solar = Math.round(w.solar * 100);
  weightsPct.area = Math.round(w.area * 100);
  weightsPct.grid = Math.round(w.grid * 100);
  weightsPct.slope = Math.round(w.slope * 100);
  weightsPct.infrastructure = Math.round(w.infrastructure * 100);
  runName.value = label;
  runPreview();
}

function resetToDefault() {
  applyPreset(store.defaultWeights, "Default Assessment Weights");
}

async function runPreview() {
  error.value = null;
  successMsg.value = null;
  if (!isWeightValid.value) {
    error.value = `Weights must total 100%. Currently ${totalPct.value.toFixed(1)}%.`;
    return;
  }
  loading.value = true;
  try {
    previewResult.value = await solarApi.analyze({
      weights: toDecimalWeights(),
      name: runName.value,
      preview: true,
    });
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Backend validation rejected weights.";
  } finally {
    loading.value = false;
  }
}

async function applyAndSave() {
  error.value = null;
  successMsg.value = null;
  if (!isWeightValid.value) {
    error.value = `Weights must total 100%. Currently ${totalPct.value.toFixed(1)}%.`;
    return;
  }
  loading.value = true;
  try {
    const res = await solarApi.analyze({
      weights: toDecimalWeights(),
      name: runName.value || "Custom Weighted Analysis",
      preview: false,
      update_active_weights: true,
    });
    previewResult.value = res;
    if (res.run_id) {
      store.setActiveRun(res.run_id);
    }
    await store.refreshGlobalState();
    successMsg.value = `Saved AnalysisRun #${res.run_id} (${res.name}). All ${res.sites_analyzed} site scores recalculated.`;
  } catch (err: any) {
    error.value = err?.response?.data?.message || "Failed to persist scoring recalculation.";
  } finally {
    loading.value = false;
  }
}

async function loadHistoricalRun(runId: number) {
  loading.value = true;
  error.value = null;
  try {
    const detail = await solarApi.getAnalysisHistoryDetail(runId);
    const w = detail.weights_snapshot;
    weightsPct.solar = Math.round(w.solar * 100);
    weightsPct.area = Math.round(w.area * 100);
    weightsPct.grid = Math.round(w.grid * 100);
    weightsPct.slope = Math.round(w.slope * 100);
    weightsPct.infrastructure = Math.round(w.infrastructure * 100);
    runName.value = detail.name;
    store.setActiveRun(runId);
    await runPreview();
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await store.refreshGlobalState();
  const w = store.activeWeights;
  weightsPct.solar = Math.round(w.solar * 100);
  weightsPct.area = Math.round(w.area * 100);
  weightsPct.grid = Math.round(w.grid * 100);
  weightsPct.slope = Math.round(w.slope * 100);
  weightsPct.infrastructure = Math.round(w.infrastructure * 100);
  await runPreview();
});
</script>

<template>
  <div class="space-y-6">
    <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
      <!-- Weight Controls -->
      <div class="xl:col-span-4 space-y-5">
        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] space-y-4"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <h2 class="font-display text-base font-bold text-slate-900 dark:text-white">MCDA Weight Configuration</h2>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Adjust criteria weights. Backend validates sum = 100%.
              </p>
            </div>
            <span
              :class="
                isWeightValid
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800'
                  : 'bg-red-50 text-red-700 border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800'
              "
              class="rounded-full border px-2.5 py-1 text-xs font-mono font-bold tabular-nums shrink-0"
            >
              Total: {{ totalPct.toFixed(0) }}%
            </span>
          </div>

          <!-- Live Allocation Stacked Bar -->
          <div class="space-y-1.5">
            <div class="h-2.5 w-full rounded-full overflow-hidden flex bg-slate-100 dark:bg-slate-800 gap-0.5">
              <div
                v-for="param in parameterMeta"
                :key="param.key"
                :class="param.barColor"
                :style="{ width: `${Math.min(100, (weightsPct[param.key] / Math.max(100, totalPct)) * 100)}%` }"
                :title="`${param.label}: ${weightsPct[param.key]}%`"
              ></div>
            </div>
            <div v-if="!isWeightValid" class="flex items-center justify-between text-[11px] text-amber-700 dark:text-amber-300">
              <span>Sum is {{ totalPct.toFixed(0) }}% (must equal 100%)</span>
              <button
                @click="normalizeToHundred"
                class="inline-flex items-center gap-1 font-semibold underline hover:text-amber-900"
              >
                <Scale class="h-3 w-3" />
                Auto-balance to 100%
              </button>
            </div>
          </div>

          <div>
            <label class="block text-[11px] font-bold uppercase tracking-[0.06em] text-slate-500 dark:text-slate-400 mb-1.5">
              Scenario Name
            </label>
            <input
              v-model="runName"
              type="text"
              class="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
            />
          </div>

          <div class="space-y-4">
            <div v-for="param in parameterMeta" :key="param.key" class="space-y-1.5">
              <div class="flex items-center justify-between text-xs">
                <div class="flex items-center gap-2">
                  <span :class="param.barColor" class="h-2.5 w-2.5 rounded-full shrink-0"></span>
                  <div>
                    <span class="font-semibold text-slate-800 dark:text-slate-200">{{ param.label }}</span>
                    <span class="block text-[11px] text-slate-400">{{ param.desc }}</span>
                  </div>
                </div>
                <div class="flex items-center gap-1">
                  <input
                    v-model.number="weightsPct[param.key]"
                    type="number"
                    min="0"
                    max="100"
                    step="1"
                    class="w-16 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1 text-right font-mono text-xs font-bold"
                  />
                  <span class="text-xs text-slate-500">%</span>
                </div>
              </div>
              <input
                v-model.number="weightsPct[param.key]"
                type="range"
                min="0"
                max="100"
                step="1"
                :class="param.accentClass"
                class="w-full cursor-pointer"
              />
            </div>
          </div>

          <!-- Presets -->
          <div class="pt-3 border-t border-slate-100 dark:border-slate-800">
            <p class="text-[10px] font-bold uppercase tracking-[0.08em] text-slate-400 mb-2">Scenario Presets</p>
            <div class="flex flex-wrap gap-1.5">
              <button
                @click="resetToDefault"
                class="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-[11px] font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                Assessment Default
              </button>
              <button
                @click="applyPreset({ solar: 0.5, area: 0.2, grid: 0.15, slope: 0.1, infrastructure: 0.05 }, 'Solar Irradiance Priority')"
                class="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-[11px] font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                Solar First
              </button>
              <button
                @click="applyPreset({ solar: 0.25, area: 0.2, grid: 0.35, slope: 0.15, infrastructure: 0.05 }, 'Grid Access Priority')"
                class="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-[11px] font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                Grid Priority
              </button>
            </div>
          </div>

          <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
            {{ error }}
          </div>
          <div
            v-if="successMsg"
            class="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 flex items-center gap-2"
          >
            <CheckCircle2 class="h-4 w-4 shrink-0" />
            <span>{{ successMsg }}</span>
          </div>

          <div class="flex flex-col sm:flex-row gap-2 pt-1">
            <button
              @click="runPreview"
              :disabled="loading || !isWeightValid"
              class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2.5 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-50 transition-colors"
            >
              <Eye class="h-3.5 w-3.5" />
              Preview Impact
            </button>
            <button
              @click="applyAndSave"
              :disabled="loading || !isWeightValid"
              class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50 shadow-sm transition-colors"
            >
              <Play class="h-3.5 w-3.5" />
              Apply & Save Run
            </button>
          </div>

          <button
            @click="resetToDefault"
            class="w-full inline-flex items-center justify-center gap-1.5 rounded-lg text-xs font-medium text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 py-1"
          >
            <RotateCcw class="h-3.5 w-3.5" />
            Reset to Original Assessment Weights (35/25/20/15/5)
          </button>
        </div>

        <!-- Saved Analysis History -->
        <div
          class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
        >
          <div class="flex items-center gap-2 mb-3">
            <History class="h-4 w-4 text-slate-400" />
            <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white">Persisted Analysis History</h3>
          </div>
          <div class="space-y-2 max-h-64 overflow-y-auto pr-1">
            <button
              v-for="run in store.historyRuns"
              :key="run.run_id"
              @click="loadHistoricalRun(run.run_id)"
              :class="
                store.activeRunId === run.run_id
                  ? 'border-emerald-400 bg-emerald-50/60 dark:bg-emerald-950/30'
                  : 'border-slate-200/80 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/50'
              "
              class="w-full text-left rounded-xl border p-3 transition-colors"
            >
              <div class="flex items-center justify-between text-xs font-semibold">
                <span class="truncate pr-2">#{{ run.run_id }} {{ run.name }}</span>
                <span class="font-mono text-emerald-600 shrink-0">Avg {{ run.average_score.toFixed(2) }}</span>
              </div>
              <p class="text-[11px] font-mono text-slate-500 mt-1">
                S:{{ (run.weights_snapshot.solar * 100).toFixed(0) }}% ·
                A:{{ (run.weights_snapshot.area * 100).toFixed(0) }}% ·
                G:{{ (run.weights_snapshot.grid * 100).toFixed(0) }}% ·
                Sl:{{ (run.weights_snapshot.slope * 100).toFixed(0) }}% ·
                I:{{ (run.weights_snapshot.infrastructure * 100).toFixed(0) }}%
              </p>
            </button>
          </div>
        </div>
      </div>

      <!-- Preview & Rank Comparison Table -->
      <div
        class="xl:col-span-8 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden flex flex-col"
      >
        <div class="p-5 border-b border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div class="flex items-center gap-2">
              <h3 class="font-display text-base font-bold text-slate-900 dark:text-white">
                {{ previewResult?.preview ? "Live Score Preview (Unsaved)" : "Applied Ranking Comparison" }}
              </h3>
              <span
                v-if="previewResult?.preview"
                class="rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[10px] font-bold text-amber-700"
              >
                PREVIEW
              </span>
            </div>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Comparing custom weighting against the default assessment baseline
            </p>
          </div>

          <div class="flex flex-wrap items-center gap-3">
            <div v-if="previewResult" class="flex items-center gap-3 text-xs font-mono bg-slate-50 dark:bg-slate-800 px-3 py-1.5 rounded-lg border border-slate-200/70 dark:border-slate-700">
              <span>Avg: <strong class="text-slate-900 dark:text-white">{{ previewResult.average_score.toFixed(2) }}</strong></span>
              <span class="text-slate-400">Baseline: {{ previewResult.baseline_average_score.toFixed(2) }}</span>
            </div>
            <div class="relative w-44">
              <Search class="h-3.5 w-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                v-model="rankingSearch"
                type="text"
                placeholder="Filter sites..."
                class="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 pl-8 pr-2.5 py-1.5 text-xs"
              />
            </div>
          </div>
        </div>

        <div class="overflow-x-auto flex-1">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-50 dark:bg-slate-800/70 text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
              <tr>
                <th class="px-4 py-3">New Rank</th>
                <th class="px-4 py-3">Shift</th>
                <th class="px-4 py-3">Site Name</th>
                <th class="px-4 py-3">New Score</th>
                <th class="px-4 py-3">Baseline</th>
                <th class="px-4 py-3">Delta</th>
                <th class="px-4 py-3">Category</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
              <tr
                v-for="row in filteredRankings"
                :key="row.site_id"
                class="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors"
              >
                <td class="px-4 py-2.5 font-mono font-bold text-slate-800 dark:text-slate-200">#{{ row.rank }}</td>
                <td class="px-4 py-2.5 font-mono">
                  <span
                    v-if="row.rank_change_vs_baseline > 0"
                    class="inline-flex items-center gap-0.5 rounded bg-emerald-50 dark:bg-emerald-950/60 px-1.5 py-0.5 text-emerald-700 dark:text-emerald-300 font-semibold"
                  >
                    <ArrowUp class="h-3 w-3" />+{{ row.rank_change_vs_baseline }}
                  </span>
                  <span
                    v-else-if="row.rank_change_vs_baseline < 0"
                    class="inline-flex items-center gap-0.5 rounded bg-orange-50 dark:bg-orange-950/60 px-1.5 py-0.5 text-orange-700 dark:text-orange-300 font-semibold"
                  >
                    <ArrowDown class="h-3 w-3" />{{ row.rank_change_vs_baseline }}
                  </span>
                  <span v-else class="text-slate-400">—</span>
                </td>
                <td class="px-4 py-2.5 font-semibold">
                  <RouterLink :to="`/sites/${row.site_id}`" class="hover:text-emerald-600 hover:underline text-slate-900 dark:text-white">
                    {{ row.site_name }}
                  </RouterLink>
                </td>
                <td class="px-4 py-2.5 font-mono font-bold">{{ row.total_suitability_score.toFixed(2) }}</td>
                <td class="px-4 py-2.5 font-mono text-slate-500">{{ row.baseline_score.toFixed(2) }}</td>
                <td class="px-4 py-2.5 font-mono font-semibold">
                  <span
                    :class="
                      row.score_change_vs_baseline > 0
                        ? 'text-emerald-600'
                        : row.score_change_vs_baseline < 0
                          ? 'text-orange-600'
                          : 'text-slate-400'
                    "
                  >
                    {{ row.score_change_vs_baseline > 0 ? "+" : "" }}{{ row.score_change_vs_baseline.toFixed(2) }}
                  </span>
                </td>
                <td class="px-4 py-2.5">
                  <ScoreBadge :category="row.category" />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>
