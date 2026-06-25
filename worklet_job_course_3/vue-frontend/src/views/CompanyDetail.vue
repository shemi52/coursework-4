<template>
  <div class="container" v-if="company">
    <div class="back" @click="$router.push('/companies')">← Все компании</div>

    <div class="detail-card">
      <div class="header">
        <div class="logo">
          <img v-if="company.logo_url_full" :src="company.logo_url_full" />
          <span v-else>{{ company.name[0] }}</span>
        </div>
        <div>
          <h1>
            {{ company.name }}
            <span v-if="company.verified" class="badge badge-blue">Верифицирована</span>
            <span v-if="company.is_trusted" class="badge badge-green">Надёжный</span>
          </h1>
          <p v-if="company.city" class="text-muted">📍 {{ company.city }}</p>
          <a v-if="company.website" :href="company.website" target="_blank" class="website">{{ company.website }}</a>
          <p v-if="company.description" class="desc">{{ company.description }}</p>
        </div>
      </div>
    </div>

    <div class="section-title">Вакансии компании</div>

    <div v-for="v in vacancies" :key="v.id" class="vacancy-card" @click="$router.push(`/vacancies/${v.id}`)">
      <div class="card-left">
        <h3>{{ v.title }}</h3>
        <div class="meta">
          <span>📅{{ formatDate(v.created_at) }}</span>
          <span>👁 {{ v.views_count }}</span>
        </div>
        <div class="badges">
          <span class="badge badge-blue">{{ v.employment_type_display }}</span>
          <span class="badge badge-gray">{{ v.experience_display }}</span>
        </div>
      </div>
      <div class="card-right">
        <div class="salary">{{ v.salary_range }}</div>
        <button class="btn-primary btn-sm" @click.stop="$router.push(`/vacancies/${v.id}`)">Подробнее</button>
      </div>
    </div>

    <div v-if="vacancies.length === 0" class="empty-state">
      <div class="icon"></div>
      <p>Нет активных вакансий.</p>
    </div>

    <ReviewSection target="company" :target-id="company.id" />
  </div>
  <div v-else class="loading">Загрузка...</div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getCompany } from '../api/index.js'
import ReviewSection from '../components/ReviewSection.vue'

const route = useRoute()
const company = ref(null)
const vacancies = ref([])
const formatDate = (d) => new Date(d).toLocaleDateString('ru-RU')

onMounted(async () => {
  const { data } = await getCompany(route.params.id)
  company.value = data.company
  vacancies.value = data.vacancies
})
</script>

<style scoped>
.container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
.back { color: #6b7280; font-size: 14px; cursor: pointer; margin-bottom: 20px; }
.back:hover { color: #4f8ef7; }
.loading { text-align: center; padding: 60px; color: #6b7280; }
.detail-card { background: #fff; border-radius: 16px; padding: 32px; border: 1px solid #e8ecf0; margin-bottom: 24px; }
.header { display: flex; gap: 20px; align-items: flex-start; }
.logo { width: 80px; height: 80px; border-radius: 14px; background: #eff6ff; display: flex; align-items: center; justify-content: center; font-size: 32px; font-weight: 800; color: #4f8ef7; flex-shrink: 0; overflow: hidden; }
.logo img { width: 100%; height: 100%; object-fit: cover; }
h1 { font-size: 26px; font-weight: 800; margin-bottom: 6px; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.text-muted { font-size: 13px; color: #6b7280; margin-top: 4px; }
.website { font-size: 14px; color: #4f8ef7; display: block; margin-top: 4px; }
.desc { color: #4b5563; line-height: 1.6; margin-top: 12px; font-size: 15px; }
.badge { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.badge-blue { background: #eff6ff; color: #3b82f6; }
.badge-green { background: #ecfdf5; color: #10b981; }
.section-title { font-size: 20px; font-weight: 800; margin-bottom: 16px; }
.vacancy-card { background: #fff; border-radius: 12px; padding: 20px 24px; margin-bottom: 12px; border: 1px solid #e8ecf0; display: flex; justify-content: space-between; align-items: center; gap: 20px; cursor: pointer; transition: all .2s; }
.vacancy-card:hover { border-color: #4f8ef7; box-shadow: 0 4px 20px rgba(79,142,247,.12); }
.card-left { flex: 1; }
.card-left h3 { font-size: 16px; font-weight: 700; margin-bottom: 6px; }
.meta { display: flex; gap: 16px; margin-bottom: 8px; }
.meta span { font-size: 13px; color: #6b7280; }
.badges { display: flex; gap: 8px; }
.badge-gray { background: #f3f4f6; color: #6b7280; }
.card-right { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; }
.salary { font-size: 16px; font-weight: 700; color: #10b981; }
.btn-primary { background: #4f8ef7; color: #fff; border: none; border-radius: 8px; padding: 8px 20px; font-size: 14px; font-weight: 600; cursor: pointer; }
.btn-primary:hover { background: #3a7ae8; }
.btn-sm { padding: 6px 14px; font-size: 13px; }
.empty-state { text-align: center; padding: 40px; color: #9ca3af; }
.empty-state .icon { font-size: 40px; margin-bottom: 10px; }
</style>
