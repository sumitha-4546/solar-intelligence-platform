<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import {
  AlertCircle,
  Briefcase,
  CheckCircle2,
  Lock,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Wrench,
  Zap,
} from "lucide-vue-next";
import { solarApi } from "@/services/api";
import type { AiAdvisorResponse } from "@/types/solar";

const props = defineProps<{
  siteId: number;
  runId: number | null;
}>();

const advisorData = ref<AiAdvisorResponse | null>(null);
const loading = ref(false);
const checkingCache = ref(true);
const error = ref<string | null>(null);

async function fetchCached() {
  checkingCache.value = true;
  error.value = null;
  try {
    advisorData.value = await solarApi.getAiAdvisor(props.siteId, props.runId);
  } catch {
    advisorData.value = null;
  } finally {
    checkingCache.value = false;
  }
}

async function generateAdvice(refresh = false) {
  loading.value = true;
  error.value = null;
  try {
    advisorData.value = await solarApi.generateAiAdvisor(props.siteId, {
      runId: props.runId,
      refresh,
    });
  } catch (err: any) {
    error.value =
      err?.response?.data?.message ||
      "Unable to generate AI Solar Site Advisor brief. Please check Gemini API configuration.";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchCached);
watch(() => [props.siteId, props.runId], fetchCached);

const readinessClasses = computed(() => {
  const status = advisorData.value?.advice?.investment_readiness.status;
  switch (status) {
    case "High Readiness":
      return "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800";
    case "Conditional Readiness":
      return "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800";
    case "Needs Mitigation":
      return "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800";
    default:
      return "bg-red-50 text-red-700 border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800";
  }
});
</script>

<template>
  <section
    class="rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-[0_1px_2px_rgba(15,23,42,0.04)] overflow-hidden"
  >
    <!-- Header -->
    <div
      class="px-6 py-5 border-b border-slate-100 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
    >
      <div class="space-y-1">
        <div class="flex flex-wrap items-center gap-2">
          <span
            class="inline-flex items-center gap-1.5 rounded-md bg-emerald-600/10 border border-emerald-500/20 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700 dark:text-emerald-300"
          >
            <Sparkles class="h-3.5 w-3.5" />
            AI Solar Site Advisor
          </span>
          <span
            class="inline-flex items-center gap-1 rounded-md bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-2 py-0.5 text-[11px] font-semibold text-slate-600 dark:text-slate-300"
          >
            <Lock class="h-3 w-3 text-slate-400" />
            Deterministic Scores Locked
          </span>
          <span v-if="advisorData?.model" class="text-[11px] font-mono text-slate-400">
            {{ advisorData.model }}
          </span>
        </div>
        <h3 class="font-display text-base font-bold text-slate-900 dark:text-white">
          Google Gemini Executive Site Assessment
        </h3>
        <p class="text-xs text-slate-500 dark:text-slate-400">
          Synthesizes pre-computed Python MCDA scores into natural-language advisory guidance without altering any scores.
        </p>
      </div>

      <div class="flex items-center gap-2 shrink-0">
        <button
          v-if="!advisorData?.advice"
          @click="generateAdvice(false)"
          :disabled="loading || checkingCache"
          class="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50 shadow-sm transition-colors"
        >
          <Sparkles class="h-4 w-4" />
          {{ loading ? "Analyzing Site..." : "Generate AI Advisor Brief" }}
        </button>
        <button
          v-else
          @click="generateAdvice(true)"
          :disabled="loading"
          class="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-50 transition-colors"
        >
          <RefreshCw :class="loading ? 'animate-spin' : ''" class="h-3.5 w-3.5" />
          {{ loading ? "Regenerating..." : "Regenerate Brief" }}
        </button>
      </div>
    </div>

    <!-- Body -->
    <div class="p-6">
      <div
        v-if="error"
        class="rounded-xl border border-red-200 bg-red-50 dark:bg-red-950/30 dark:border-red-900 p-4 text-xs text-red-700 dark:text-red-300 flex items-start gap-2.5"
      >
        <AlertCircle class="h-4 w-4 shrink-0 mt-0.5" />
        <div>
          <p class="font-semibold">AI Advisor Error</p>
          <p class="mt-0.5">{{ error }}</p>
        </div>
      </div>

      <div v-else-if="loading" class="space-y-3 py-4">
        <div class="h-4 w-3/4 rounded bg-slate-200 dark:bg-slate-800 animate-pulse"></div>
        <div class="h-4 w-full rounded bg-slate-200 dark:bg-slate-800 animate-pulse"></div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 pt-3">
          <div class="h-28 rounded-xl bg-slate-100 dark:bg-slate-800/60 animate-pulse"></div>
          <div class="h-28 rounded-xl bg-slate-100 dark:bg-slate-800/60 animate-pulse"></div>
        </div>
      </div>

      <div
        v-else-if="!advisorData?.advice"
        class="rounded-xl border border-dashed border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-800/30 p-6 text-center space-y-2"
      >
        <Sparkles class="h-6 w-6 text-emerald-600 mx-auto" />
        <p class="text-sm font-semibold text-slate-800 dark:text-slate-200">
          On-Demand AI Site Briefing Ready
        </p>
        <p class="text-xs text-slate-500 dark:text-slate-400 max-w-lg mx-auto">
          Click <strong>Generate AI Advisor Brief</strong> to obtain Gemini's natural-language site summary, engineering improvements, grid/road infrastructure actions, and investment-readiness rating grounded strictly in this site's locked scores.
        </p>
      </div>

      <div v-else class="space-y-5">
        <!-- 1. Natural Language Explanation + 6. Investment Readiness -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div
            class="lg:col-span-2 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-4 space-y-2"
          >
            <p class="text-[11px] font-bold uppercase tracking-[0.08em] text-slate-500 dark:text-slate-400">
              1. Natural-Language Suitability Explanation
            </p>
            <p class="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
              {{ advisorData.advice.natural_language_explanation }}
            </p>
          </div>

          <div
            class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30 p-4 space-y-2.5"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.08em] text-slate-500">
                <Briefcase class="h-3.5 w-3.5 text-emerald-600" />
                Investment Readiness
              </span>
              <span :class="readinessClasses" class="rounded-full border px-2.5 py-0.5 text-[11px] font-bold">
                {{ advisorData.advice.investment_readiness.status }}
              </span>
            </div>
            <p class="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
              {{ advisorData.advice.investment_readiness.summary }}
            </p>
            <div class="pt-2 border-t border-slate-200/70 dark:border-slate-700">
              <p class="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Next Steps</p>
              <ul class="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                <li
                  v-for="(step, i) in advisorData.advice.investment_readiness.key_next_steps"
                  :key="i"
                  class="flex gap-1.5"
                >
                  <span class="font-mono text-emerald-600 font-bold">{{ i + 1 }}.</span>
                  <span>{{ step }}</span>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <!-- 2–5 Structured Advisory Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="rounded-xl border border-emerald-200/70 dark:border-emerald-900/60 p-4 space-y-2">
            <div class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
              <CheckCircle2 class="h-4 w-4" />
              2. Site Strengths
            </div>
            <ul class="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
              <li v-for="(item, i) in advisorData.advice.strengths" :key="i" class="leading-relaxed">
                • {{ item }}
              </li>
            </ul>
          </div>

          <div class="rounded-xl border border-amber-200/70 dark:border-amber-900/60 p-4 space-y-2">
            <div class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400">
              <ShieldAlert class="h-4 w-4" />
              3. Weaknesses & Limitations
            </div>
            <ul class="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
              <li v-for="(item, i) in advisorData.advice.weaknesses_and_limitations" :key="i" class="leading-relaxed">
                • {{ item }}
              </li>
            </ul>
          </div>

          <div class="rounded-xl border border-blue-200/70 dark:border-blue-900/60 p-4 space-y-2">
            <div class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-blue-700 dark:text-blue-400">
              <Wrench class="h-4 w-4" />
              4. Potential Improvement Recommendations
            </div>
            <ul class="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
              <li v-for="(item, i) in advisorData.advice.improvement_recommendations" :key="i" class="leading-relaxed">
                • {{ item }}
              </li>
            </ul>
          </div>

          <div class="rounded-xl border border-violet-200/70 dark:border-violet-900/60 p-4 space-y-2">
            <div class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-violet-700 dark:text-violet-400">
              <Zap class="h-4 w-4" />
              5. Infrastructure Recommendations
            </div>
            <ul class="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
              <li v-for="(item, i) in advisorData.advice.infrastructure_recommendations" :key="i" class="leading-relaxed">
                • {{ item }}
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
