<template>
  <div class="container" v-if="vacancy">
    <div class="back" @click="$router.back()">← Все вакансии</div>

    <div class="layout">
      <div class="main">
        <div class="detail-card">
          <div class="text-muted" style="margin-bottom:8px">{{ formatDate(vacancy.created_at) }} · 👁 {{ vacancy.views_count }} просмотров</div>
          <h1>{{ vacancy.title }}</h1>
          <div class="badges" style="margin:16px 0">
            <span class="badge badge-green salary-badge">{{ vacancy.salary_range }}</span>
            <span class="badge badge-blue">{{ vacancy.employment_type_display }}</span>
            <span class="badge badge-gray">{{ vacancy.experience_display }}</span>
            <span v-if="vacancy.category" class="badge badge-orange">{{ vacancy.category.name }}</span>
          </div>
          <hr />
          <div v-if="vacancy.description" class="section">
            <h3>Описание</h3>
            <p>{{ vacancy.description }}</p>
          </div>
          <div v-if="vacancy.requirements" class="section">
            <h3>Требования</h3>
            <p>{{ vacancy.requirements }}</p>
          </div>
          <div v-if="vacancy.skills_required" class="section">
            <h3>Требуемые навыки текстом</h3>
            <p>{{ vacancy.skills_required }}</p>
          </div>
          <div v-if="vacancy.skills && vacancy.skills.length" class="section">
            <h3>Навыки</h3>
            <div class="badges" style="margin-top:10px">
              <span v-for="s in vacancy.skills" :key="s.skill_name" class="badge badge-blue skill-badge">
                {{ s.skill_name }} <span class="level">· {{ s.level_display }}</span>
              </span>
            </div>
          </div>

          <div v-if="vacancy.company" class="employer-card">
            <div class="employer-avatar">
              <img v-if="vacancy.company.logo_url_full" :src="vacancy.company.logo_url_full" />
              <span v-else>{{ vacancy.company.name[0] }}</span>
            </div>
            <div>
              <div class="text-muted" style="margin-bottom:4px">Работодатель</div>
              <h3 class="company-name" @click="$router.push(`/companies/${vacancy.company.id}`)">
                {{ vacancy.company.name }}
              </h3>
              <p v-if="vacancy.company.city" class="text-muted">📍 {{ vacancy.company.city }}</p>
              <p v-if="vacancy.company.description" class="company-desc">{{ vacancy.company.description.substring(0, 120) }}...</p>
            </div>
          </div>
        </div>
      </div>

      <div class="sidebar">
        <div class="sidebar-card">
          <div class="salary-big">{{ vacancy.salary_range }}</div>
          <button v-if="canApply" class="btn-apply" @click="openApply">✉ Откликнуться</button>
          <button v-else-if="!isAuthenticated" class="btn-apply" @click="applyError = 'Сначала войдите в аккаунт соискателя'; showApply = true">✉ Откликнуться</button>
          <div v-else class="apply-notice">Отклики доступны только соискателям</div>
          <button class="btn-back" @click="$router.back()">← Назад</button>
          <hr />
          <div class="text-muted">
            <p>ID объекта: {{ vacancy.id }}</p>
            <p>📅 {{ formatDate(vacancy.created_at) }}</p>
            <p>Обновлено: {{ formatDate(vacancy.updated_at) }}</p>
            <p>Статус: {{ vacancy.is_active ? 'активна' : 'неактивна' }}</p>
            <p>Откликов: {{ vacancy.applications_count }}</p>
            <p v-if="vacancy.location" style="margin-top:6px">📍 {{ vacancy.location }}</p>
          </div>
        </div>
      </div>
    </div>

    <ReviewSection target="vacancy" :target-id="vacancy.id" />

    <div v-if="showApply" class="apply-modal" @click.self="showApply = false">
      <div class="apply-box">
        <h2>Отклик на «{{ vacancy.title }}»</h2>
        <div v-if="applySuccess" class="success-msg">✅ Отклик успешно отправлен!</div>
        <div v-else-if="applyError" class="error-msg">❌ {{ applyError }}</div>
        <div v-else>
          <div class="form-group">
            <label>Сопроводительное письмо</label>
            <textarea v-model="applyForm.cover_letter" rows="5" placeholder="Расскажите почему вы подходите..."></textarea>
          </div>
          <div class="form-group">
            <label>Резюме (файл, необязательно)</label>
            <input type="file" @change="e => applyForm.resume = e.target.files[0]" accept=".pdf,.doc,.docx" />
          </div>
          <div class="form-actions">
            <button class="btn-apply" @click="submitApply" :disabled="applying">
              {{ applying ? 'Отправка...' : 'Отправить' }}
            </button>
            <button class="btn-back" @click="showApply = false">Отмена</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div v-else-if="loading" class="loading">Загрузка...</div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { getVacancy, applyToVacancy } from '../api/index.js'
import { useAuth } from '../store/auth.js'
import ReviewSection from '../components/ReviewSection.vue'

const route = useRoute()
const { isAuthenticated, user } = useAuth()
const vacancy = ref(null)
const loading = ref(true)
const showApply = ref(false)
const applyForm = ref({ cover_letter: '', resume: null })
const applying = ref(false)
const applySuccess = ref(false)
const applyError = ref('')
const canApply = computed(() => isAuthenticated.value && user.value?.role === 'candidate')

const formatDate = (d) => new Date(d).toLocaleDateString('ru-RU')

const openApply = () => {
  applyError.value = ''
  applySuccess.value = false
  showApply.value = true
}

const submitApply = async () => {
  if (!isAuthenticated.value) {
    applyError.value = 'Сначала войдите в аккаунт соискателя'
    return
  }
  if (user.value?.role !== 'candidate') {
    applyError.value = 'Откликаться на вакансии может только соискатель'
    return
  }
  applying.value = true
  applyError.value = ''
  try {
    await applyToVacancy(vacancy.value.id, applyForm.value)
    applySuccess.value = true
  } catch (e) {
    const data = e.response?.data
    applyError.value = data?.detail || Object.values(data || {}).flat().join(' ') || 'Ошибка при отправке отклика'
  } finally {
    applying.value = false
  }
}

onMounted(async () => {
  const { data } = await getVacancy(route.params.id)
  vacancy.value = data
  loading.value = false
})
</script>

<style scoped>
.container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
.back { color: #6b7280; font-size: 14px; cursor: pointer; margin-bottom: 20px; }
.back:hover { color: #4f8ef7; }
.loading { text-align: center; padding: 60px; color: #6b7280; }

.layout { display: grid; grid-template-columns: 1fr 300px; gap: 20px; align-items: start; }
.detail-card { background: #fff; border-radius: 16px; padding: 32px; border: 1px solid #e8ecf0; }
.detail-card h1 { font-size: 28px; font-weight: 800; margin-bottom: 8px; }
hr { border: none; border-top: 1px solid #f3f4f6; margin: 20px 0; }
.section { margin-bottom: 20px; }
.section h3 { font-size: 16px; font-weight: 700; margin-bottom: 10px; color: #374151; }
.section p { color: #4b5563; line-height: 1.7; font-size: 15px; white-space: pre-wrap; }

.badges { display: flex; gap: 8px; flex-wrap: wrap; }
.badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 13px; font-weight: 600; }
.badge-blue { background: #eff6ff; color: #3b82f6; }
.badge-gray { background: #f3f4f6; color: #6b7280; }
.badge-orange { background: #fff7ed; color: #f97316; }
.badge-green { background: #ecfdf5; color: #10b981; }
.salary-badge { font-size: 16px; padding: 6px 16px; }
.skill-badge { font-size: 13px; padding: 5px 12px; }
.level { opacity: .6; font-weight: 400; }

.employer-card { background: #f8faff; border-radius: 12px; padding: 20px; display: flex; gap: 16px; align-items: flex-start; margin-top: 24px; border: 1px solid #e0e8ff; }
.employer-avatar { width: 64px; height: 64px; border-radius: 12px; background: #4f8ef7; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 24px; font-weight: 800; flex-shrink: 0; overflow: hidden; }
.employer-avatar img { width: 100%; height: 100%; object-fit: cover; }
.company-name { font-size: 17px; font-weight: 700; cursor: pointer; color: #1a1a2e; margin-bottom: 4px; }
.company-name:hover { color: #4f8ef7; }
.company-desc { font-size: 13px; color: #4b5563; margin-top: 6px; line-height: 1.5; }

.sidebar-card { background: #fff; border-radius: 16px; padding: 24px; border: 1px solid #e8ecf0; position: sticky; top: 80px; }
.salary-big { font-size: 22px; font-weight: 800; color: #10b981; margin-bottom: 16px; }
.btn-apply { width: 100%; padding: 12px; background: #10b981; color: #fff; border: none; border-radius: 8px; font-size: 15px; font-weight: 600; cursor: pointer; margin-bottom: 10px; transition: background .2s; }
.btn-apply:hover { background: #059669; }
.btn-apply:disabled { background: #9ca3af; cursor: not-allowed; }
.apply-notice { padding: 12px; margin-bottom: 10px; border-radius: 8px; background: #f3f4f6; color: #6b7280; font-size: 13px; text-align: center; }
.btn-back { width: 100%; padding: 10px; background: #f3f4f6; color: #374151; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; margin-bottom: 16px; }
.btn-back:hover { background: #e5e7eb; }
.text-muted { font-size: 13px; color: #6b7280; }

.apply-modal { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 200; }
.apply-box { background: #fff; border-radius: 16px; padding: 32px; width: 500px; max-width: 90vw; }
.apply-box h2 { font-size: 20px; font-weight: 800; margin-bottom: 20px; }
.form-group { margin-bottom: 16px; }
.form-group label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; color: #374151; }
.form-group textarea, .form-group input[type=file] { width: 100%; padding: 10px; border: 1.5px solid #e5e7eb; border-radius: 8px; font-size: 14px; font-family: inherit; }
.form-group textarea:focus { outline: none; border-color: #4f8ef7; }
.form-actions { display: flex; gap: 10px; margin-top: 20px; }
.form-actions .btn-apply { flex: 1; margin: 0; }
.form-actions .btn-back { flex: 1; margin: 0; }
.success-msg { background: #ecfdf5; color: #059669; padding: 16px; border-radius: 8px; font-weight: 600; text-align: center; }
.error-msg { background: #fef2f2; color: #dc2626; padding: 16px; border-radius: 8px; font-weight: 600; text-align: center; }

@media (max-width: 760px) {
  .container { padding: 24px 16px; }
  .layout { grid-template-columns: 1fr; }
  .detail-card { padding: 22px 18px; }
  .detail-card h1 { font-size: 24px; }
  .sidebar-card { position: static; padding: 20px; }
  .employer-card { align-items: flex-start; }
  .company-name { overflow-wrap: anywhere; }
  .apply-box { padding: 24px 20px; }
}
</style>
