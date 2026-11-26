<script setup lang="ts">
import { computed } from "vue";
import type { SuitabilityCategory } from "@/types/solar";

const props = defineProps<{
  category: SuitabilityCategory | string;
  score?: number;
}>();

const badgeClasses = computed(() => {
  switch (props.category) {
    case "Excellent":
      return "bg-emerald-50 text-emerald-700 border-emerald-200/90 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/80";
    case "Good":
      return "bg-blue-50 text-blue-700 border-blue-200/90 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800/80";
    case "Moderate":
      return "bg-amber-50 text-amber-800 border-amber-200/90 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/80";
    case "Poor":
      return "bg-orange-50 text-orange-700 border-orange-200/90 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800/80";
    default:
      return "bg-red-50 text-red-700 border-red-200/90 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800/80";
  }
});

const dotColor = computed(() => {
  switch (props.category) {
    case "Excellent":
      return "bg-emerald-500";
    case "Good":
      return "bg-blue-500";
    case "Moderate":
      return "bg-amber-500";
    case "Poor":
      return "bg-orange-500";
    default:
      return "bg-red-500";
  }
});
</script>

<template>
  <span
    :class="badgeClasses"
    class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold whitespace-nowrap"
  >
    <span :class="dotColor" class="h-1.5 w-1.5 rounded-full shrink-0"></span>
    <span>{{ category }}</span>
    <span v-if="score !== undefined" class="font-mono tabular-nums font-bold">
      {{ score.toFixed(1) }}
    </span>
  </span>
</template>
