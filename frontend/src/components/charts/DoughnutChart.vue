<script setup lang="ts">
import { computed } from "vue";
import { Doughnut } from "vue-chartjs";
import { ArcElement, Chart as ChartJS, Legend, Tooltip, type ChartData, type ChartOptions } from "chart.js";
import { useSolarStore } from "@/stores/solarStore";

ChartJS.register(ArcElement, Tooltip, Legend);

const store = useSolarStore();

defineProps<{
  data: ChartData<"doughnut">;
}>();

const options = computed<ChartOptions<"doughnut">>(() => {
  const tickColor = store.darkMode ? "#cbd5e1" : "#475569";
  return {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "66%",
    plugins: {
      legend: {
        position: "right",
        labels: {
          color: tickColor,
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 8,
          padding: 12,
          font: { size: 11, family: "Inter, sans-serif", weight: 500 },
        },
      },
      tooltip: {
        backgroundColor: "#0f172a",
        titleColor: "#f8fafc",
        bodyColor: "#e2e8f0",
        padding: 10,
        cornerRadius: 8,
      },
    },
  };
});
</script>

<template>
  <Doughnut :data="data" :options="options" />
</template>
