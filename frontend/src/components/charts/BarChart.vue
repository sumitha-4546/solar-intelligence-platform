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
import { useSolarStore } from "@/stores/solarStore";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const store = useSolarStore();

const props = defineProps<{
  data: ChartData<"bar">;
  horizontal?: boolean;
  maxY?: number;
  showLegend?: boolean;
}>();

const options = computed<ChartOptions<"bar">>(() => {
  const isDark = store.darkMode;
  const tickColor = isDark ? "#94a3b8" : "#64748b";
  const gridColor = isDark ? "rgba(148, 163, 184, 0.12)" : "rgba(148, 163, 184, 0.2)";

  return {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: props.horizontal ? "y" : "x",
    interaction: {
      mode: "index",
      intersect: false,
    },
    plugins: {
      legend: {
        display: Boolean(props.showLegend),
        position: "bottom",
        labels: {
          color: tickColor,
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
        borderColor: "rgba(148, 163, 184, 0.2)",
        borderWidth: 1,
        padding: 10,
        cornerRadius: 8,
        displayColors: true,
        boxPadding: 4,
      },
    },
    scales: {
      x: {
        beginAtZero: true,
        max: props.horizontal && props.maxY ? props.maxY : undefined,
        border: { display: false },
        grid: {
          display: Boolean(props.horizontal),
          color: gridColor,
        },
        ticks: { color: tickColor, font: { size: 11, family: "Inter, sans-serif" } },
      },
      y: {
        beginAtZero: true,
        max: !props.horizontal && props.maxY ? props.maxY : undefined,
        border: { display: false },
        grid: {
          display: !props.horizontal,
          color: gridColor,
        },
        ticks: { color: tickColor, font: { size: 11, family: "Inter, sans-serif" } },
      },
    },
  };
});
</script>

<template>
  <Bar :data="data" :options="options" />
</template>
