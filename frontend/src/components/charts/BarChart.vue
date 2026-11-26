<script setup lang="ts">
import { computed } from "vue";
import { Bar } from "vue-chartjs";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
  type ChartData,
  type ChartOptions,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const props = defineProps<{
  data: ChartData<"bar">;
  horizontal?: boolean;
  maxY?: number;
  showLegend?: boolean;
}>();

const options = computed<ChartOptions<"bar">>(() => ({
  responsive: true,
  maintainAspectRatio: false,
  indexAxis: props.horizontal ? "y" : "x",
  plugins: {
    legend: {
      display: Boolean(props.showLegend),
      position: "bottom",
      labels: { boxWidth: 12, font: { size: 11 } },
    },
  },
  scales: {
    x: {
      beginAtZero: true,
      max: props.horizontal && props.maxY ? props.maxY : undefined,
      grid: { color: "rgba(148, 163, 184, 0.15)" },
      ticks: { font: { size: 11 } },
    },
    y: {
      beginAtZero: true,
      max: !props.horizontal && props.maxY ? props.maxY : undefined,
      grid: { color: "rgba(148, 163, 184, 0.15)" },
      ticks: { font: { size: 11 } },
    },
  },
}));
</script>

<template>
  <Bar :data="data" :options="options" />
</template>
