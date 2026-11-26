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
import { useSolarStore } from "@/stores/solarStore";

ChartJS.register(RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend);

const store = useSolarStore();

defineProps<{
  data: ChartData<"radar">;
}>();

const options = computed<ChartOptions<"radar">>(() => {
  const isDark = store.darkMode;
  const labelColor = isDark ? "#cbd5e1" : "#334155";
  const gridColor = isDark ? "rgba(148, 163, 184, 0.2)" : "rgba(148, 163, 184, 0.25)";
  return {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      r: {
        min: 0,
        max: 100,
        ticks: {
          stepSize: 20,
          backdropColor: "transparent",
          color: isDark ? "#64748b" : "#94a3b8",
          font: { size: 10 },
        },
        grid: { color: gridColor },
        angleLines: { color: gridColor },
        pointLabels: { color: labelColor, font: { size: 11, weight: 600, family: "Inter, sans-serif" } },
      },
    },
    plugins: {
      legend: {
        position: "bottom",
        labels: {
          color: labelColor,
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 8,
          padding: 14,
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
  <Radar :data="data" :options="options" />
</template>
