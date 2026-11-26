<script setup lang="ts">
import { computed } from "vue";
import { Radar } from "vue-chartjs";
import {
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  PointElement,
  RadialLinearScale,
  Tooltip,
  type ChartData,
  type ChartOptions,
} from "chart.js";

ChartJS.register(RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend);

defineProps<{
  data: ChartData<"radar">;
}>();

const options = computed<ChartOptions<"radar">>(() => ({
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    r: {
      min: 0,
      max: 100,
      ticks: { stepSize: 20, backdropColor: "transparent", font: { size: 10 } },
      grid: { color: "rgba(148, 163, 184, 0.25)" },
      angleLines: { color: "rgba(148, 163, 184, 0.25)" },
      pointLabels: { font: { size: 11, weight: 600 } },
    },
  },
  plugins: {
    legend: {
      position: "bottom",
      labels: { boxWidth: 12, font: { size: 11 } },
    },
  },
}));
</script>

<template>
  <Radar :data="data" :options="options" />
</template>
