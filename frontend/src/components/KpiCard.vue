<script setup lang="ts">
import type { Component } from "vue";

defineProps<{
  title: string;
  value: string | number;
  subtitle?: string;
  icon: Component;
  accent?: "emerald" | "blue" | "amber" | "slate";
  interactive?: boolean;
}>();
</script>

<template>
  <div
    :class="
      interactive
        ? 'hover:border-emerald-300 dark:hover:border-emerald-700 hover:shadow-md cursor-pointer'
        : 'hover:shadow-sm'
    "
    class="group relative rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-all duration-150 overflow-hidden"
  >
    <div
      :class="{
        'bg-emerald-500': accent === 'emerald' || !accent,
        'bg-blue-500': accent === 'blue',
        'bg-amber-500': accent === 'amber',
        'bg-slate-400': accent === 'slate',
      }"
      class="absolute top-0 left-0 right-0 h-0.5 opacity-80"
    ></div>

    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0 flex-1">
        <p class="text-[11px] font-bold uppercase tracking-[0.08em] text-slate-500 dark:text-slate-400">
          {{ title }}
        </p>
        <p class="mt-2 font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white tabular-nums truncate">
          {{ value }}
        </p>
        <p v-if="subtitle" class="mt-1.5 text-xs text-slate-500 dark:text-slate-400 truncate">
          {{ subtitle }}
        </p>
      </div>
      <div
        :class="{
          'bg-emerald-50 text-emerald-600 ring-emerald-500/15 dark:bg-emerald-950/60 dark:text-emerald-400':
            accent === 'emerald' || !accent,
          'bg-blue-50 text-blue-600 ring-blue-500/15 dark:bg-blue-950/60 dark:text-blue-400': accent === 'blue',
          'bg-amber-50 text-amber-600 ring-amber-500/15 dark:bg-amber-950/60 dark:text-amber-400': accent === 'amber',
          'bg-slate-100 text-slate-700 ring-slate-500/10 dark:bg-slate-800 dark:text-slate-300': accent === 'slate',
        }"
        class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ring-1"
      >
        <component :is="icon" class="h-5 w-5" />
      </div>
    </div>
  </div>
</template>
