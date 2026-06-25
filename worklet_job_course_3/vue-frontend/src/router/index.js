import { createRouter, createWebHistory } from 'vue-router'
import VacancyList from '../views/VacancyList.vue'
import VacancyDetail from '../views/VacancyDetail.vue'
import CompanyList from '../views/CompanyList.vue'
import CompanyDetail from '../views/CompanyDetail.vue'
import MyApplications from '../views/MyApplications.vue'
import Dashboard from '../views/Dashboard.vue'

export default createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: '/', component: VacancyList },
    { path: '/vacancies/:id', component: VacancyDetail },
    { path: '/companies', component: CompanyList },
    { path: '/companies/:id', component: CompanyDetail },
    { path: '/my-applications', component: MyApplications },
    { path: '/dashboard', component: Dashboard },
  ]
})
