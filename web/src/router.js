import { createRouter, createWebHistory } from 'vue-router'
import LifeSimulator from './views/LifeSimulator.vue'
import Admin from './views/Admin.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: LifeSimulator },
    { path: '/admin', component: Admin },
  ],
})

export default router
