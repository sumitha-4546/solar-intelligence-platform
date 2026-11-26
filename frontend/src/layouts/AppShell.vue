<script setup lang="ts">
import { ref } from "vue";
import { RouterLink, useRoute } from "vue-router";
import {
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

const navItems = [
  { to: "/", label: "Executive Overview", icon: LayoutDashboard },
  { to: "/explorer", label: "Geospatial Explorer", icon: MapIcon },
  { to: "/compare", label: "Site Comparison", icon: GitCompare },
  { to: "/scoring", label: "Scoring Config", icon: SlidersHorizontal },
  { to: "/analytics", label: "Analytics & Reports", icon: BarChart3 },
  { to: "/data", label: "Data Management", icon: Database },
];

const isActive = (path: string) => {
  if (path === "/") return route.path === "/";
  return route.path.startsWith(path);
};
</script>

<template>
  <div class="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
    <!-- Mobile Sidebar Backdrop -->
    <div
      v-if="mobileMenuOpen"
      class="fixed inset-0 z-40 bg-slate-950/60 lg:hidden"
      @click="mobileMenuOpen = false"
    ></div>

    <!-- Navy/Slate Enterprise Sidebar -->
    <aside
      :class="mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'"
      class="fixed inset-y-0 left-0 z-50 w-64 bg-slate-900 text-slate-200 flex flex-col border-r border-slate-800 transition-transform duration-200 lg:static lg:shrink-0"
    >
      <div class="flex items-center justify-between px-5 h-16 border-b border-slate-800">
        <RouterLink to="/" class="flex items-center gap-2.5">
          <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-400">
            <Sun class="h-5 w-5" />
          </div>
          <div>
            <span class="block text-sm font-bold tracking-tight text-white">SOLAR INTELLIGENCE</span>
            <span class="block text-[10px] font-medium uppercase tracking-widest text-emerald-400">Geospatial Analytics</span>
          </div>
        </RouterLink>
        <button class="lg:hidden text-slate-400 hover:text-white" @click="mobileMenuOpen = false">
          <X class="h-5 w-5" />
        </button>
      </div>

      <nav class="flex-1 px-3 py-5 space-y-1 overflow-y-auto">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          @click="mobileMenuOpen = false"
          :class="
            isActive(item.to)
              ? 'bg-slate-800/90 text-white border-l-2 border-emerald-400'
              : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-100 border-l-2 border-transparent'
          "
          class="flex items-center gap-3 px-3 py-2.5 rounded-r-lg text-sm font-medium transition-colors"
        >
          <component
            :is="item.icon"
            :class="isActive(item.to) ? 'text-emerald-400' : 'text-slate-500'"
            class="h-4 w-4 shrink-0"
          />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <div class="p-4 border-t border-slate-800 space-y-3 text-xs">
        <div class="rounded-lg bg-slate-800/70 p-3 border border-slate-700/60">
          <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Active Weights</p>
          <div class="mt-2 grid grid-cols-2 gap-x-2 gap-y-1 font-mono text-[11px] text-slate-300 tabular-nums">
            <span>Solar: {{ (store.activeWeights.solar * 100).toFixed(0) }}%</span>
            <span>Area: {{ (store.activeWeights.area * 100).toFixed(0) }}%</span>
            <span>Grid: {{ (store.activeWeights.grid * 100).toFixed(0) }}%</span>
            <span>Slope: {{ (store.activeWeights.slope * 100).toFixed(0) }}%</span>
            <span class="col-span-2">Road Infra: {{ (store.activeWeights.infrastructure * 100).toFixed(0) }}%</span>
          </div>
        </div>
        <div class="flex items-center justify-between text-[11px] text-slate-400">
          <span>Spatial Engine</span>
          <span class="font-mono text-emerald-400">
            {{ store.spatialMode === "postgis_geography" ? "PostGIS" : "PG + Haversine" }}
          </span>
        </div>
      </div>
    </aside>

    <!-- Main Analytical Workspace -->
    <div class="flex-1 flex flex-col min-w-0">
      <header
        class="sticky top-0 z-30 h-16 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 sm:px-6 flex items-center justify-between gap-4"
      >
        <div class="flex items-center gap-3 min-w-0">
          <button
            class="lg:hidden p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            @click="mobileMenuOpen = true"
          >
            <Menu class="h-5 w-5" />
          </button>
          <div class="min-w-0">
            <h1 class="text-base sm:text-lg font-semibold text-slate-900 dark:text-white truncate">
              {{ route.meta?.title || "Solar Intelligence" }}
            </h1>
          </div>
        </div>

        <div class="flex items-center gap-3">
          <div v-if="store.historyRuns.length > 0" class="hidden sm:flex items-center gap-2">
            <label class="text-xs font-medium text-slate-500 dark:text-slate-400">Analysis Run:</label>
            <select
              :value="store.activeRunId ?? ''"
              @change="store.setActiveRun(Number(($event.target as HTMLSelectElement).value) || null)"
              class="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            >
              <option v-for="run in store.historyRuns" :key="run.run_id" :value="run.run_id">
                #{{ run.run_id }} — {{ run.name }} (Avg {{ run.average_score.toFixed(1) }})
              </option>
            </select>
          </div>

          <button
            @click="store.toggleDarkMode()"
            :title="store.darkMode ? 'Switch to light workspace' : 'Switch to dark workspace'"
            class="p-2 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <Sun v-if="store.darkMode" class="h-4 w-4 text-amber-400" />
            <Moon v-else class="h-4 w-4" />
          </button>
        </div>
      </header>

      <main class="flex-1 p-4 sm:p-6 max-w-[1600px] w-full mx-auto">
        <slot />
      </main>
    </div>
  </div>
</template>
