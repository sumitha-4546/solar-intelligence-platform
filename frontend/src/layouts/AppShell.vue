<script setup lang="ts">
import { computed, ref } from "vue";
import { RouterLink, useRoute } from "vue-router";
import {
  Activity,
  BarChart3,
  Database,
  GitCompare,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  Moon,
  SlidersHorizontal,
  Sun,
  X,
} from "lucide-vue-next";
import { useSolarStore } from "@/stores/solarStore";

const route = useRoute();
const store = useSolarStore();
const mobileMenuOpen = ref(false);

const navGroups = [
  {
    label: "Intelligence",
    items: [
      { to: "/", label: "Executive Overview", icon: LayoutDashboard },
      { to: "/explorer", label: "Geospatial Explorer", icon: MapIcon },
    ],
  },
  {
    label: "Decision Workbench",
    items: [
      { to: "/compare", label: "Site Comparison", icon: GitCompare, badge: () => store.compareSiteIds.length },
      { to: "/scoring", label: "Scoring Config", icon: SlidersHorizontal },
      { to: "/analytics", label: "Analytics & Reports", icon: BarChart3 },
    ],
  },
  {
    label: "Data & Spatial",
    items: [
      { to: "/data", label: "Data Management", icon: Database },
    ],
  },
];

const isActive = (path: string) => {
  if (path === "/") return route.path === "/";
  return route.path.startsWith(path);
};

const weightSegments = computed(() => [
  { key: "solar", label: "Solar", pct: Math.round(store.activeWeights.solar * 100), color: "bg-amber-400" },
  { key: "area", label: "Area", pct: Math.round(store.activeWeights.area * 100), color: "bg-emerald-400" },
  { key: "grid", label: "Grid", pct: Math.round(store.activeWeights.grid * 100), color: "bg-sky-400" },
  { key: "slope", label: "Slope", pct: Math.round(store.activeWeights.slope * 100), color: "bg-violet-400" },
  { key: "infra", label: "Infra", pct: Math.round(store.activeWeights.infrastructure * 100), color: "bg-teal-300" },
]);
</script>

<template>
  <div class="min-h-screen flex bg-slate-100/70 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
    <!-- Mobile Sidebar Backdrop -->
    <div
      v-if="mobileMenuOpen"
      class="fixed inset-0 z-40 bg-slate-950/60 backdrop-blur-xs lg:hidden"
      @click="mobileMenuOpen = false"
    ></div>

    <!-- Navy/Slate Enterprise Sidebar -->
    <aside
      :class="mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'"
      class="fixed inset-y-0 left-0 z-50 w-64 bg-[#0b1220] text-slate-300 flex flex-col border-r border-slate-800/80 transition-transform duration-200 lg:static lg:shrink-0"
    >
      <!-- Brand Header -->
      <div class="flex items-center justify-between px-5 h-16 border-b border-slate-800/80">
        <RouterLink to="/" class="flex items-center gap-3 group">
          <div
            class="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/15 border border-emerald-400/30 text-emerald-400 shadow-inner group-hover:bg-emerald-500/25 transition-colors"
          >
            <Sun class="h-5 w-5" />
          </div>
          <div>
            <span class="block font-display text-sm font-bold tracking-tight text-white leading-tight">
              SOLAR INTELLIGENCE
            </span>
            <span class="block text-[10px] font-semibold uppercase tracking-[0.14em] text-emerald-400/90 mt-0.5">
              GIS Analytics Suite
            </span>
          </div>
        </RouterLink>
        <button class="lg:hidden text-slate-400 hover:text-white p-1" @click="mobileMenuOpen = false">
          <X class="h-5 w-5" />
        </button>
      </div>

      <!-- Categorized Navigation -->
      <nav class="flex-1 px-3 py-5 space-y-6 overflow-y-auto">
        <div v-for="group in navGroups" :key="group.label">
          <p class="px-3 mb-2 text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">
            {{ group.label }}
          </p>
          <div class="space-y-1">
            <RouterLink
              v-for="item in group.items"
              :key="item.to"
              :to="item.to"
              @click="mobileMenuOpen = false"
              :class="
                isActive(item.to)
                  ? 'bg-slate-800/90 text-white shadow-sm ring-1 ring-white/10'
                  : 'text-slate-400 hover:bg-slate-800/45 hover:text-slate-100'
              "
              class="relative flex items-center justify-between gap-2.5 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all"
            >
              <span
                v-if="isActive(item.to)"
                class="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-r-full bg-emerald-400"
              ></span>
              <span class="flex items-center gap-3 min-w-0">
                <component
                  :is="item.icon"
                  :class="isActive(item.to) ? 'text-emerald-400' : 'text-slate-500'"
                  class="h-4 w-4 shrink-0 transition-colors"
                />
                <span class="truncate">{{ item.label }}</span>
              </span>
              <span
                v-if="item.badge"
                class="rounded-full bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] font-mono font-semibold text-slate-300"
              >
                {{ item.badge() }}
              </span>
            </RouterLink>
          </div>
        </div>
      </nav>

      <!-- Active MCDA Weights & Spatial Diagnostics -->
      <div class="p-4 border-t border-slate-800/80 space-y-3 bg-slate-900/40">
        <RouterLink
          to="/scoring"
          class="block rounded-xl bg-slate-900/90 p-3.5 border border-slate-800 hover:border-slate-700 transition-colors"
        >
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-bold uppercase tracking-[0.1em] text-slate-400">MCDA Weights</span>
            <span class="text-[10px] font-medium text-emerald-400">Adjust &rarr;</span>
          </div>

          <!-- Visual Stacked Weight Bar -->
          <div class="mt-2.5 h-2 w-full rounded-full overflow-hidden flex bg-slate-800 gap-0.5">
            <div
              v-for="seg in weightSegments"
              :key="seg.key"
              :class="seg.color"
              :style="{ width: `${seg.pct}%` }"
              :title="`${seg.label}: ${seg.pct}%`"
            ></div>
          </div>

          <div class="mt-2.5 grid grid-cols-2 gap-x-2 gap-y-1 font-mono text-[11px] text-slate-300 tabular-nums">
            <span>Solar {{ Math.round(store.activeWeights.solar * 100) }}%</span>
            <span>Area {{ Math.round(store.activeWeights.area * 100) }}%</span>
            <span>Grid {{ Math.round(store.activeWeights.grid * 100) }}%</span>
            <span>Slope {{ Math.round(store.activeWeights.slope * 100) }}%</span>
            <span class="col-span-2 text-slate-400">Infra {{ Math.round(store.activeWeights.infrastructure * 100) }}%</span>
          </div>
        </RouterLink>

        <div class="flex items-center justify-between px-1 text-[11px] text-slate-400">
          <span class="inline-flex items-center gap-1.5">
            <span class="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            Spatial Engine
          </span>
          <span class="font-mono text-emerald-400 font-medium">
            {{ store.spatialMode === "mysql_spatial_st_distance_sphere" ? "MySQL Spatial" : "Haversine" }}
          </span>
        </div>
      </div>
    </aside>

    <!-- Main Analytical Workspace -->
    <div class="flex-1 flex flex-col min-w-0">
      <header
        class="sticky top-0 z-30 h-16 bg-white/90 dark:bg-slate-900/90 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800 px-4 sm:px-6 flex items-center justify-between gap-4"
      >
        <div class="flex items-center gap-3 min-w-0">
          <button
            class="lg:hidden p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            @click="mobileMenuOpen = true"
          >
            <Menu class="h-5 w-5" />
          </button>
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h1 class="font-display text-base sm:text-lg font-bold tracking-tight text-slate-900 dark:text-white truncate">
                {{ route.meta?.title || "Solar Intelligence" }}
              </h1>
              <span
                class="hidden md:inline-flex items-center gap-1 rounded-full bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200/80 dark:border-emerald-800 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300"
              >
                <Activity class="h-3 w-3" />
                Live
              </span>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-2.5 sm:gap-3">
          <div v-if="store.historyRuns.length > 0" class="hidden sm:flex items-center gap-2">
            <label class="text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              Run
            </label>
            <select
              :value="store.activeRunId ?? ''"
              @change="store.setActiveRun(Number(($event.target as HTMLSelectElement).value) || null)"
              class="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500/40 cursor-pointer"
            >
              <option v-for="run in store.historyRuns" :key="run.run_id" :value="run.run_id">
                #{{ run.run_id }} · {{ run.name }} (Avg {{ run.average_score.toFixed(1) }})
              </option>
            </select>
          </div>

          <button
            @click="store.toggleDarkMode()"
            :title="store.darkMode ? 'Switch to light workspace' : 'Switch to dark workspace'"
            class="p-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
          >
            <Sun v-if="store.darkMode" class="h-4 w-4 text-amber-400" />
            <Moon v-else class="h-4 w-4" />
          </button>
        </div>
      </header>

      <main class="flex-1 p-4 sm:p-6 lg:p-7 max-w-[1600px] w-full mx-auto">
        <slot />
      </main>
    </div>
  </div>
</template>
