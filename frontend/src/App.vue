<script setup lang="ts">
import { onMounted } from "vue";
import { RouterView } from "vue-router";
import AppShell from "@/layouts/AppShell.vue";
import { useSolarStore } from "@/stores/solarStore";

const store = useSolarStore();

onMounted(() => {
  store.refreshGlobalState();
});
</script>

<template>
  <AppShell>
    <RouterView />
  </AppShell>
</template>
