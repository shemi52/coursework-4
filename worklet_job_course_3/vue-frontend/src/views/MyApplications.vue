<template>
  <div class="container">
    <div class="header-row">
      <div class="section-title">Мои отклики</div>
      <button class="btn-toggle" @click="toggleHideRejected">
        {{ hideRejected ? 'Показать все' : 'Скрыть отказы' }}
      </button>
    </div>

    <div v-if="loading" class="loading">Загрузка...</div>

    <div v-for="app in applications" :key="app.id" class="app-card">
      <div class="info">
        <h4 @click="$router.push(`/vacancies/${app.vacancy_id}`)">{{ app.vacancy_title }}</h4>
        <p>🏢 {{ app.company_name }} · 📅 {{ formatDate(app.created_at) }}
          <a v-if="app.resume_url" :href="app.resume_url" target="_blank" class="resume-link">📄 Резюме</a>
        </p>
      </div>
      <div class="actions">
        <span class="badge" :class="statusClass(app.status)">{{ app.status_display }}</span>
        <button class="btn-delete" @click="remove(app.id)">Удалить</button>
      </div>
    </div>

    <div v-if="!loading && applications.length === 0" class="empty-state">
      <div class="icon"></div>
      <p>Откликов пока нет.</p>
      <button class="btn-primary" @click="$router.push('/')">Найти вакансии</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getApplications, deleteApplication } from '../api/index.js'

const applications = ref([])
const loading = ref(true)
const hideRejected = ref(false)
const formatDate = (d) => new Date(d).toLocaleDateString('ru-RU')

const statusClass = (s) => ({
  'badge-green': s === 'accepted',
  'badge-red': s === 'rejected',
  'badge-blue': s === 'interview',
  'badge-gray': s === 'pending' || s === 'reviewed',
})

const load = async () => {
  loading.value = true
  const params = hideRejected.value ? { hide_rejected: 1 } : {}
  const { data } = await getApplications(params)
  applications.value = data
  loading.value = false
}

const toggleHideRejected = () => { hideRejected.value = !hideRejected.value; load() }

const remove = async (id) => {
  if (!confirm('Удалить отклик?')) return
  await deleteApplication(id)
  applications.value = applications.value.filter(a => a.id !== id)
}

onMounted(load)
</script>

<style scoped>
.container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
.header-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.section-title { font-size: 22px; font-weight: 800; }
.btn-toggle { background: #f3f4f6; border: none; border-radius: 8px; padding: 8px 16px; font-size: 13px; color: #374151; cursor: pointer; }
.btn-toggle:hover { background: #e5e7eb; }
.loading { text-align: center; padding: 60px; color: #6b7280; }
.app-card { background: #fff; border-radius: 12px; padding: 18px 24px; margin-bottom: 10px; border: 1px solid #e8ecf0; display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.info h4 { font-size: 15px; font-weight: 700; cursor: pointer; color: #1a1a2e; margin-bottom: 4px; }
.info h4:hover { color: #4f8ef7; }
.info p { font-size: 13px; color: #6b7280; }
.resume-link { color: #4f8ef7; margin-left: 8px; }
.actions { display: flex; gap: 10px; align-items: center; flex-shrink: 0; }
.badge { display: inline-block; padding: 5px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.badge-green { background: #ecfdf5; color: #10b981; }
.badge-red { background: #fef2f2; color: #ef4444; }
.badge-blue { background: #eff6ff; color: #3b82f6; }
.badge-gray { background: #f3f4f6; color: #6b7280; }
.btn-delete { background: #fef2f2; color: #ef4444; border: none; border-radius: 8px; padding: 7px 14px; font-size: 13px; font-weight: 600; cursor: pointer; }
.btn-delete:hover { background: #fee2e2; }
.empty-state { text-align: center; padding: 60px; color: #9ca3af; }
.empty-state .icon { font-size: 48px; margin-bottom: 12px; }
.empty-state p { margin-bottom: 16px; font-size: 16px; }
.btn-primary { background: #4f8ef7; color: #fff; border: none; border-radius: 8px; padding: 10px 24px; font-size: 14px; font-weight: 600; cursor: pointer; }
</style>