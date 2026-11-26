<script setup lang="ts">
defineProps<{
  title: string;
  subtitle?: string;
}>();
</script>

<template>
  <div
    class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] flex flex-col"
  >
    <div class="mb-4 flex items-start justify-between gap-3">
      <div>
        <h3 class="font-display text-sm font-bold text-slate-900 dark:text-white tracking-tight">{{ title }}</h3>
        <p v-if="subtitle" class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{{ subtitle }}</p>
      </div>
      <slot name="action" />
    </div>
    <div class="flex-1 min-h-[255px] relative">
      <slot />
    </div>
  </div>
</template>
