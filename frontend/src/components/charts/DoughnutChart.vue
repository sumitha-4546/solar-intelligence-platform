<script setup lang="ts">
import { computed } from "vue";
import { Doughnut } from "vue-chartjs";
import { ArcElement, Chart as ChartJS, Legend, Tooltip, type ChartData, type ChartOptions } from "chart.js";

ChartJS.register(ArcElement, Tooltip, Legend);

defineProps<{
  data: ChartData<"doughnut">;
}>();

const options = computed<ChartOptions<"doughnut">>(() => ({
  responsive: true,
  maintainAspectRatio: false,
  cutout: "62%",
  plugins: {
    legend: {
      position: "right",
      labels: { boxWidth: 12, padding: 12, font: { size: 11 } },
    },
  },
}));
</script>

<template>
  <Doughnut :data="data" :options="options" />
</template>
