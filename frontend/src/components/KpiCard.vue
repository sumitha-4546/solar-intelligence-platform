<script setup lang="ts">
import type { Component } from "vue";

defineProps<{
  title: string;
  value: string | number;
  subtitle?: string;
  icon: Component;
  accent?: "emerald" | "blue" | "amber" | "slate";
}>();
</script>

<template>
  <div
    class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm transition-colors"
  >
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <p class="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {{ title }}
        </p>
        <p class="mt-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-white tabular-nums truncate">
          {{ value }}
        </p>
        <p v-if="subtitle" class="mt-1 text-xs text-slate-500 dark:text-slate-400 truncate">
          {{ subtitle }}
        </p>
      </div>
      <div
        :class="{
          'bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400': accent === 'emerald' || !accent,
          'bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400': accent === 'blue',
          'bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400': accent === 'amber',
          'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300': accent === 'slate',
        }"
        class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg"
      >
        <component :is="icon" class="h-5 w-5" />
      </div>
    </div>
  </div>
</template>
