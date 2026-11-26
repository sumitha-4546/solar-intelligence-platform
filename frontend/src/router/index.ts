import { createRouter, createWebHistory } from "vue-router";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      name: "overview",
      component: () => import("@/views/OverviewDashboard.vue"),
      meta: { title: "Executive Overview" },
    },
    {
      path: "/explorer",
      name: "explorer",
      component: () => import("@/views/GeospatialExplorer.vue"),
      meta: { title: "Geospatial Site Explorer" },
    },
    {
      path: "/sites/:id",
      name: "site-detail",
      component: () => import("@/views/SiteAnalysisDetail.vue"),
      meta: { title: "Site Analysis Details" },
    },
    {
      path: "/compare",
      name: "compare",
      component: () => import("@/views/SiteComparison.vue"),
      meta: { title: "Site Comparison" },
    },
    {
      path: "/scoring",
      name: "scoring",
      component: () => import("@/views/ScoringConfiguration.vue"),
      meta: { title: "Scoring Configuration" },
    },
    {
      path: "/analytics",
      name: "analytics",
      component: () => import("@/views/AnalyticsReports.vue"),
      meta: { title: "Analytics & Reports" },
    },
    {
      path: "/data",
      name: "data",
      component: () => import("@/views/DataManagement.vue"),
      meta: { title: "Data Management" },
    },
  ],
});

router.afterEach((to) => {
  const title = (to.meta?.title as string) || "Solar Intelligence";
  document.title = `${title} | Solar Intelligence Platform`;
});

export default router;
