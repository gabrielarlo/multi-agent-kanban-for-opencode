import { createRouter, createWebHistory } from "vue-router";
import Projects from "../views/Projects.vue";
import Board from "../views/Board.vue";
export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: Projects },
    { path: "/:projectSlug", component: Board, props: true },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});
