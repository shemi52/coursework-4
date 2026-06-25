<template>
  <div class="page">

    <div v-if="!isAuthenticated" class="auth-wall">
      <div class="auth-box">
        <div class="auth-icon">🔒</div>
        <h2>Войдите в систему</h2>
        <p>Личный кабинет доступен только авторизованным пользователям</p>
      </div>
    </div>

    <template v-else>
      <div class="page-header">
        <h1>Личный кабинет</h1>
        <p class="subtitle">Привет, {{ user?.full_name }}</p>
      </div>

      <div class="tabs">
        <button :class="['tab', tab === 'vacancies' && 'active']" @click="tab = 'vacancies'">Мои вакансии</button>
        <button :class="['tab', tab === 'companies' && 'active']" @click="tab = 'companies'">Мои компании</button>
        <button :class="['tab', tab === 'applications' && 'active']" @click="tab = 'applications'">Мои отклики</button>
      </div>

      <div v-if="tab === 'vacancies'">
        <div class="toolbar">
          <span class="count">{{ myVacancies.length }} вакансий</span>
          <button class="btn btn-blue" @click="openVacancyForm()">+ Создать вакансию</button>
        </div>
        <div v-if="loadingVacancies" class="loading">Загрузка...</div>
        <div v-for="v in myVacancies" :key="v.id" class="card">
          <div class="card-info">
            <h4>{{ v.title }}</h4>
            <p class="meta">{{ v.company?.name }} · {{ v.salary_range }}</p>
            <p class="meta">
              <span :class="v.is_active ? 'pill pill-green' : 'pill pill-gray'">
                {{ v.is_active ? 'Активна' : 'Неактивна' }}
              </span>
              &nbsp;{{ v.applications_count }} откликов · {{ formatDate(v.created_at) }}
            </p>
          </div>
          <div class="card-actions">
            <button class="btn btn-soft" @click="openVacancyApplications(v)">Отклики</button>
            <button class="btn btn-soft" @click="openVacancyForm(v)">✏ Изменить</button>
            <button class="btn btn-red-soft" @click="askDelete({ name: v.title, type: 'vacancy', id: v.id })">Удалить</button>
          </div>
        </div>
        <div v-if="!loadingVacancies && myVacancies.length === 0" class="empty">
          <div class="empty-icon"></div>
          <p>Вакансий пока нет</p>
          <button class="btn btn-blue" @click="openVacancyForm()">Создать первую</button>
        </div>
      </div>

      <div v-if="tab === 'companies'">
        <div class="toolbar">
          <span class="count">{{ myCompanies.length }} компаний</span>
          <button class="btn btn-blue" @click="openCompanyForm()">+ Добавить компанию</button>
        </div>
        <div v-if="loadingCompanies" class="loading">Загрузка...</div>
        <div v-for="c in myCompanies" :key="c.id" class="card">
          <div class="company-logo">
            <img v-if="c.logo_url_full" :src="c.logo_url_full" />
            <span v-else>{{ c.name[0] }}</span>
          </div>
          <div class="card-info">
            <h4>{{ c.name }} <span v-if="c.verified" class="pill pill-blue">Верифицирована</span></h4>
            <p class="meta">{{ c.city || 'Город не указан' }} · {{ c.vacancy_count || 0 }} вакансий</p>
          </div>
          <div class="card-actions">
            <button class="btn btn-soft" @click="openCompanyForm(c)">✏ Изменить</button>
            <button class="btn btn-red-soft" @click="askDelete({ name: c.name, type: 'company', id: c.id })">Удалить</button>
          </div>
        </div>
        <div v-if="!loadingCompanies && myCompanies.length === 0" class="empty">
          <div class="empty-icon"></div>
          <p>Компаний пока нет</p>
          <button class="btn btn-blue" @click="openCompanyForm()">Добавить компанию</button>
        </div>
      </div>

      <div v-if="tab === 'applications'">
        <div class="toolbar">
          <span class="count">{{ applications.length }} откликов</span>
          <button class="btn btn-soft" @click="hideRejected = !hideRejected">
            {{ hideRejected ? 'Показать все' : 'Скрыть отказы' }}
          </button>
        </div>
        <div v-if="loadingApps" class="loading">Загрузка...</div>
        <div v-for="app in applications" :key="app.id" class="card">
          <div class="card-info">
            <h4 class="link" @click="$router.push(`/vacancies/${app.vacancy_id}`)">{{ app.vacancy_title }}</h4>
            <p class="meta">🏢 {{ app.company_name }} · {{ formatDate(app.created_at) }}</p>
            <a v-if="app.resume_url" :href="app.resume_url" target="_blank" class="file-link">Резюме</a>
          </div>
          <div class="card-actions">
            <span :class="['status-pill', `s-${app.status}`]">{{ app.status_display }}</span>
            <button class="btn btn-red-soft" @click="askDelete({ name: app.vacancy_title, type: 'application', id: app.id })">Удалить</button>
          </div>
        </div>
        <div v-if="!loadingApps && applications.length === 0" class="empty">
          <div class="empty-icon"></div>
          <p>Откликов пока нет</p>
          <button class="btn btn-blue" @click="$router.push('/')">Найти вакансии</button>
        </div>
      </div>
    </template>

    <Teleport to="body">
      <div v-if="showVacancyModal" class="overlay" @click.self="showVacancyModal = false">
        <div class="modal">
          <div class="modal-head">
            <h2>{{ editingVacancy ? 'Редактировать вакансию' : 'Новая вакансия' }}</h2>
            <button class="x-btn" @click="showVacancyModal = false">✕</button>
          </div>
          <div class="modal-body">
            <div v-if="vacancyError" class="err-bar">{{ vacancyError }}</div>
            <div class="row2">
              <div class="f">
                <label>Название *</label>
                <input v-model="vf.title" placeholder="Python разработчик" />
              </div>
              <div class="f">
                <label>Компания</label>
                <select v-model="vf.company">
                  <option value="">Выберите компанию</option>
                  <option v-for="c in myCompanies" :key="c.id" :value="c.id">{{ c.name }}</option>
                </select>
              </div>
            </div>
            <div class="f">
              <label>Описание</label>
              <textarea v-model="vf.description" rows="3" placeholder="Расскажите о вакансии..."></textarea>
            </div>
            <div class="f">
              <label>Требования</label>
              <textarea v-model="vf.requirements" rows="3"></textarea>
            </div>
            <div class="row3">
              <div class="f">
                <label>Зарплата от</label>
                <input type="number" v-model="vf.salary_from" placeholder="100000" />
              </div>
              <div class="f">
                <label>Зарплата до</label>
                <input type="number" v-model="vf.salary_to" placeholder="150000" />
              </div>
              <div class="f">
                <label>Город</label>
                <input v-model="vf.location" placeholder="Москва" />
              </div>
            </div>
            <div class="row3">
              <div class="f">
                <label>Тип занятости</label>
                <select v-model="vf.employment_type">
                  <option value="full">Полная</option>
                  <option value="remote">Удалённая</option>
                  <option value="part">Частичная</option>
                  <option value="internship">Стажировка</option>
                  <option value="project">Проектная</option>
                </select>
              </div>
              <div class="f">
                <label>Опыт</label>
                <select v-model="vf.experience">
                  <option value="no">Без опыта</option>
                  <option value="1-3">1–3 года</option>
                  <option value="3-5">3–5 лет</option>
                  <option value="5+">Более 5 лет</option>
                </select>
              </div>
              <div class="f">
                <label>Категория</label>
                <select v-model="vf.category">
                  <option value="">Без категории</option>
                  <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
                </select>
              </div>
            </div>
            <div class="f" style="display:flex;align-items:center;gap:10px">
              <input type="checkbox" id="vac-active" v-model="vf.is_active" style="width:auto" />
              <label for="vac-active" style="text-transform:none;letter-spacing:0;font-size:14px;color:#374151">Вакансия активна</label>
            </div>
          </div>
          <div class="modal-foot">
            <button class="btn btn-blue" @click="saveVacancy" :disabled="savingVacancy">
              {{ savingVacancy ? 'Сохранение...' : (editingVacancy ? 'Сохранить' : 'Создать') }}
            </button>
            <button class="btn btn-soft" @click="showVacancyModal = false">Отмена</button>
          </div>
        </div>
      </div>
    </Teleport>

    <Teleport to="body">
      <div v-if="showCompanyModal" class="overlay" @click.self="showCompanyModal = false">
        <div class="modal">
          <div class="modal-head">
            <h2>{{ editingCompany ? 'Редактировать компанию' : 'Новая компания' }}</h2>
            <button class="x-btn" @click="showCompanyModal = false">✕</button>
          </div>
          <div class="modal-body">
            <div v-if="companyError" class="err-bar">{{ companyError }}</div>
            <div class="row2">
              <div class="f">
                <label>Название *</label>
                <input v-model="cf.name" placeholder="ООО Пример" />
              </div>
              <div class="f">
                <label>Город</label>
                <input v-model="cf.city" placeholder="Москва" />
              </div>
            </div>
            <div class="f">
              <label>Описание</label>
              <textarea v-model="cf.description" rows="3"></textarea>
            </div>
            <div class="row2">
              <div class="f">
                <label>Сайт</label>
                <input v-model="cf.website" placeholder="https://example.com" />
              </div>
              <div class="f">
                <label>URL логотипа</label>
                <input v-model="cf.logo_url" placeholder="https://..." />
              </div>
            </div>
            <div class="f">
              <label>Логотип (файл)</label>
              <input type="file" @change="e => cf.logo = e.target.files[0]" accept="image/*" />
            </div>
          </div>
          <div class="modal-foot">
            <button class="btn btn-blue" @click="saveCompany" :disabled="savingCompany">
              {{ savingCompany ? 'Сохранение...' : (editingCompany ? 'Сохранить' : 'Добавить') }}
            </button>
            <button class="btn btn-soft" @click="showCompanyModal = false">Отмена</button>
          </div>
        </div>
      </div>
    </Teleport>

    <Teleport to="body">
      <div v-if="showAppsModal" class="overlay" @click.self="showAppsModal = false">
        <div class="modal modal-wide">
          <div class="modal-head">
            <h2>Отклики на «{{ selectedVacancy?.title }}»</h2>
            <button class="x-btn" @click="showAppsModal = false">✕</button>
          </div>
          <div class="modal-body">
            <div v-if="loadingVacancyApps" class="loading">Загрузка...</div>
            <div v-for="app in vacancyApps" :key="app.id" class="app-row">
              <div class="app-row-info">
                <strong>{{ app.candidate_name || 'Кандидат' }}</strong>
                <span class="meta" style="margin-left:10px">{{ formatDate(app.created_at) }}</span>
                <a v-if="app.resume_url" :href="app.resume_url" target="_blank" class="file-link" style="margin-left:10px">Резюме</a>
                <p v-if="app.cover_letter" class="cover-text">{{ app.cover_letter }}</p>
              </div>
              <select :value="app.status" @change="changeAppStatus(app, $event.target.value)" class="status-select">
                <option value="pending">На рассмотрении</option>
                <option value="reviewed">Просмотрено</option>
                <option value="interview">На собеседование</option>
                <option value="rejected">Отказ</option>
                <option value="accepted">Принят</option>
              </select>
            </div>
            <div v-if="!loadingVacancyApps && vacancyApps.length === 0" class="empty" style="padding:24px 0">
              <p>Откликов нет</p>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <Teleport to="body">
      <div v-if="deleteTarget" class="overlay" @click.self="deleteTarget = null">
        <div class="modal modal-sm">
          <div class="modal-body" style="text-align:center;padding:36px 24px">
            <div style="font-size:44px;margin-bottom:14px"></div>
            <h3 style="font-size:18px;font-weight:700;margin-bottom:8px;color:#1a1a2e">Удалить?</h3>
            <p style="color:#6b7280;font-size:14px;margin-bottom:24px">«{{ deleteTarget.name }}»<br>Это действие нельзя отменить.</p>
            <div style="display:flex;gap:10px;justify-content:center">
              <button class="btn btn-red" @click="doDelete">Удалить</button>
              <button class="btn btn-soft" @click="deleteTarget = null">Отмена</button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useAuth } from '../store/auth.js'
import {
  getMyVacancies, getMyCompanies, getApplications,
  createVacancy, updateVacancy, deleteVacancy,
  createCompany, updateCompany, deleteCompany,
  deleteApplication, updateApplicationStatus,
  getVacancyApplications, getCategories,
} from '../api/index.js'

const { isAuthenticated, user } = useAuth()
const tab = ref('vacancies')
const formatDate = d => new Date(d).toLocaleDateString('ru-RU')

const myVacancies = ref([])
const loadingVacancies = ref(false)
const showVacancyModal = ref(false)
const editingVacancy = ref(null)
const savingVacancy = ref(false)
const vacancyError = ref('')
const emptyVF = () => ({ title: '', description: '', requirements: '', company: '', category: '', salary_from: '', salary_to: '', employment_type: 'full', experience: 'no', location: '', is_active: true })
const vf = ref(emptyVF())

const openVacancyForm = (v = null) => {
  editingVacancy.value = v
  vacancyError.value = ''
  vf.value = v ? { title: v.title, description: v.description || '', requirements: v.requirements || '', company: v.company?.id || '', category: v.category?.id || '', salary_from: v.salary_from || '', salary_to: v.salary_to || '', employment_type: v.employment_type, experience: v.experience, location: v.location || '', is_active: v.is_active } : emptyVF()
  showVacancyModal.value = true
}

const saveVacancy = async () => {
  vacancyError.value = ''
  if (!vf.value.title) { vacancyError.value = 'Укажите название'; return }
  if (!vf.value.company) { vacancyError.value = 'Выберите компанию'; return }
  savingVacancy.value = true
  try {
    if (editingVacancy.value) await updateVacancy(editingVacancy.value.id, vf.value)
    else await createVacancy(vf.value)
    showVacancyModal.value = false
    loadVacancies()
  } catch (e) { vacancyError.value = JSON.stringify(e.response?.data || 'Ошибка') }
  finally { savingVacancy.value = false }
}

const loadVacancies = async () => {
  loadingVacancies.value = true
  const { data } = await getMyVacancies()
  myVacancies.value = data
  loadingVacancies.value = false
}

const myCompanies = ref([])
const loadingCompanies = ref(false)
const showCompanyModal = ref(false)
const editingCompany = ref(null)
const savingCompany = ref(false)
const companyError = ref('')
const emptyCF = () => ({ name: '', description: '', city: '', website: '', logo_url: '', logo: null })
const cf = ref(emptyCF())

const openCompanyForm = (c = null) => {
  editingCompany.value = c
  companyError.value = ''
  cf.value = c ? { name: c.name, description: c.description || '', city: c.city || '', website: c.website || '', logo_url: c.logo_url || '', logo: null } : emptyCF()
  showCompanyModal.value = true
}

const saveCompany = async () => {
  companyError.value = ''
  if (!cf.value.name) { companyError.value = 'Укажите название'; return }
  savingCompany.value = true
  try {
    if (editingCompany.value) await updateCompany(editingCompany.value.id, cf.value)
    else await createCompany(cf.value)
    showCompanyModal.value = false
    loadCompanies()
  } catch (e) { companyError.value = JSON.stringify(e.response?.data || 'Ошибка') }
  finally { savingCompany.value = false }
}

const loadCompanies = async () => {
  loadingCompanies.value = true
  const { data } = await getMyCompanies()
  myCompanies.value = data
  loadingCompanies.value = false
}

const applications = ref([])
const loadingApps = ref(false)
const hideRejected = ref(false)

const loadApplications = async () => {
  loadingApps.value = true
  const { data } = await getApplications(hideRejected.value ? { hide_rejected: 1 } : {})
  applications.value = data
  loadingApps.value = false
}

watch(hideRejected, loadApplications)

const showAppsModal = ref(false)
const selectedVacancy = ref(null)
const vacancyApps = ref([])
const loadingVacancyApps = ref(false)

const openVacancyApplications = async (v) => {
  selectedVacancy.value = v
  showAppsModal.value = true
  loadingVacancyApps.value = true
  const { data } = await getVacancyApplications(v.id)
  vacancyApps.value = data
  loadingVacancyApps.value = false
}

const changeAppStatus = async (app, newStatus) => {
  const { data } = await updateApplicationStatus(app.id, newStatus)
  app.status = data.status
  app.status_display = data.status_display
}

const deleteTarget = ref(null)
const askDelete = (target) => { deleteTarget.value = target }
const doDelete = async () => {
  const { type, id } = deleteTarget.value
  if (type === 'vacancy') { await deleteVacancy(id); loadVacancies() }
  if (type === 'company') { await deleteCompany(id); loadCompanies() }
  if (type === 'application') { await deleteApplication(id); applications.value = applications.value.filter(a => a.id !== id) }
  deleteTarget.value = null
}

const categories = ref([])

onMounted(async () => {
  if (!isAuthenticated.value) return
  const [, , , cats] = await Promise.all([loadVacancies(), loadCompanies(), loadApplications(), getCategories()])
  categories.value = cats.data
})

watch(isAuthenticated, (val) => {
  if (val) {
    Promise.all([loadVacancies(), loadCompanies(), loadApplications(), getCategories().then(r => { categories.value = r.data })])
  }
})
</script>

<style scoped>
.page { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 26px; font-weight: 800; color: #1a1a2e; }
.subtitle { font-size: 15px; color: #6b7280; margin-top: 4px; }

.auth-wall { display: flex; justify-content: center; align-items: center; min-height: 60vh; }
.auth-box { text-align: center; background: #fff; border-radius: 16px; padding: 48px; border: 1px solid #e5e7eb; }
.auth-icon { font-size: 48px; margin-bottom: 16px; }
.auth-box h2 { font-size: 22px; font-weight: 800; color: #1a1a2e; margin-bottom: 8px; }
.auth-box p { color: #6b7280; font-size: 15px; }

.tabs { display: flex; gap: 4px; border-bottom: 2px solid #e5e7eb; margin-bottom: 24px; }
.tab { background: none; border: none; padding: 10px 20px; font-size: 14px; font-weight: 600; color: #6b7280; cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -2px; transition: all .2s; }
.tab:hover { color: #1a1a2e; }
.tab.active { color: #4f8ef7; border-bottom-color: #4f8ef7; }

.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.count { font-size: 14px; color: #6b7280; }
.loading { text-align: center; padding: 40px; color: #9ca3af; font-size: 15px; }

.card { background: #fff; border-radius: 12px; padding: 18px 24px; margin-bottom: 10px; border: 1px solid #e5e7eb; display: flex; align-items: center; gap: 16px; transition: border-color .2s; }
.card:hover { border-color: #4f8ef7; }
.company-logo { width: 48px; height: 48px; border-radius: 10px; background: #eff6ff; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 800; color: #4f8ef7; flex-shrink: 0; overflow: hidden; }
.company-logo img { width: 100%; height: 100%; object-fit: cover; }
.card-info { flex: 1; }
.card-info h4 { font-size: 15px; font-weight: 700; color: #1a1a2e; margin-bottom: 4px; }
.card-info h4.link { cursor: pointer; }
.card-info h4.link:hover { color: #4f8ef7; }
.meta { font-size: 13px; color: #6b7280; margin-top: 2px; }
.card-actions { display: flex; gap: 8px; flex-shrink: 0; align-items: center; }
.file-link { color: #4f8ef7; font-size: 13px; }

.pill { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; }
.pill-green { background: #ecfdf5; color: #059669; }
.pill-gray { background: #f3f4f6; color: #6b7280; }
.pill-blue { background: #eff6ff; color: #3b82f6; }

.status-pill { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.s-accepted { background: #ecfdf5; color: #059669; }
.s-rejected { background: #fef2f2; color: #dc2626; }
.s-interview { background: #eff6ff; color: #3b82f6; }
.s-pending, .s-reviewed { background: #f3f4f6; color: #6b7280; }

.empty { text-align: center; padding: 48px 20px; color: #9ca3af; }
.empty-icon { font-size: 40px; margin-bottom: 10px; }
.empty p { font-size: 15px; margin-bottom: 14px; }

.btn { display: inline-block; padding: 8px 16px; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer; border: none; transition: opacity .2s; }
.btn:disabled { opacity: .6; cursor: not-allowed; }
.btn-blue { background: #4f8ef7; color: #fff; }
.btn-blue:hover { background: #3a7ae8; }
.btn-soft { background: #f0f4ff; color: #4f8ef7; }
.btn-soft:hover { background: #e0eaff; }
.btn-red { background: #dc2626; color: #fff; }
.btn-red:hover { background: #b91c1c; }
.btn-red-soft { background: #fef2f2; color: #dc2626; }
.btn-red-soft:hover { background: #fee2e2; }

.overlay { position: fixed; inset: 0; background: rgba(0,0,0,.55); display: flex; align-items: center; justify-content: center; z-index: 999; padding: 20px; }
.modal { background: #fff; border-radius: 16px; width: 660px; max-width: 100%; max-height: 90vh; display: flex; flex-direction: column; box-shadow: 0 20px 60px rgba(0,0,0,.2); }
.modal-wide { width: 740px; }
.modal-sm { width: 400px; }
.modal-head { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px; border-bottom: 1px solid #e5e7eb; background: #fff; border-radius: 16px 16px 0 0; }
.modal-head h2 { font-size: 17px; font-weight: 800; color: #1a1a2e; }
.x-btn { background: #f3f4f6; border: none; width: 30px; height: 30px; border-radius: 8px; font-size: 16px; cursor: pointer; color: #6b7280; display: flex; align-items: center; justify-content: center; }
.x-btn:hover { background: #e5e7eb; }
.modal-body { padding: 24px; overflow-y: auto; flex: 1; background: #fff; }
.modal-foot { padding: 16px 24px; border-top: 1px solid #e5e7eb; display: flex; gap: 10px; background: #fff; border-radius: 0 0 16px 16px; }

.row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.row3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px; }
.f { margin-bottom: 14px; }
.f label { display: block; font-size: 11px; font-weight: 700; color: #9ca3af; margin-bottom: 5px; text-transform: uppercase; letter-spacing: .5px; }
.f input, .f textarea, .f select { width: 100%; padding: 9px 12px; border: 1.5px solid #e5e7eb; border-radius: 8px; font-size: 14px; color: #1a1a2e; background: #fff; font-family: inherit; transition: border-color .15s; box-sizing: border-box; }
.f input:focus, .f textarea:focus, .f select:focus { outline: none; border-color: #4f8ef7; }
.err-bar { background: #fef2f2; color: #dc2626; padding: 12px 16px; border-radius: 8px; font-size: 14px; margin-bottom: 16px; border: 1px solid #fecaca; }

.app-row { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; padding: 14px 0; border-bottom: 1px solid #f3f4f6; }
.app-row:last-child { border-bottom: none; }
.app-row-info strong { font-size: 14px; font-weight: 700; color: #1a1a2e; }
.cover-text { font-size: 13px; color: #6b7280; margin-top: 6px; line-height: 1.5; }
.status-select { padding: 7px 10px; border: 1.5px solid #e5e7eb; border-radius: 8px; font-size: 13px; background: #fff; color: #1a1a2e; cursor: pointer; }
.status-select:focus { outline: none; border-color: #4f8ef7; }
</style>
