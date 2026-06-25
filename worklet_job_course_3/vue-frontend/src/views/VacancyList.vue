<template>
  <main class="home-page">
    <section class="hero" :style="{ backgroundImage: heroBackground }">
      <div class="hero-overlay"></div>
      <div class="hero-content">
        <h1>WORKLET</h1>
        <p>Сезонные проекты - работа мечты с полным погружением</p>
      </div>
      <form class="search-box" @submit.prevent="performHeroSearch">
        <input v-model="filters.search" placeholder="Введите название, компанию или город" />
        <button type="submit">Найти</button>
      </form>
    </section>

    <section class="about-section">
      <div class="section-heading">
        <h2>О нас</h2>
        <p>Worklet собирает вакансии, компании и быстрые карьерные сценарии на одной странице.</p>
      </div>

      <div class="about-list">
        <article v-for="item in aboutCards" :key="item.title" class="about-card">
          <div class="about-text">
            <h3>{{ item.title }}</h3>
            <p>{{ item.text }}</p>
          </div>
          <img :src="item.image" :alt="item.title" />
        </article>
      </div>
    </section>

    <section ref="resultsSection" class="container">
      <div class="filters-panel">
        <div class="filter-group">
          <label>Категория</label>
          <select v-model="filters.category" @change="load">
            <option value="">Все категории</option>
            <option v-for="c in categories" :key="c.id" :value="c.slug">
              {{ c.vacancy_count !== undefined ? `${c.name} (${c.vacancy_count})` : c.name }}
            </option>
          </select>
        </div>
        <div class="filter-group">
          <label>Город</label>
          <input
            v-model="filters.city"
            list="city-options"
            @keyup.enter="load"
            placeholder="Например, Москва"
          />
          <datalist id="city-options">
            <option v-for="city in cities" :key="city" :value="city" />
          </datalist>
        </div>
        <div class="filter-group">
          <label>Тип занятости</label>
          <select v-model="filters.employment" @change="load">
            <option value="">Все типы</option>
            <option v-for="item in employmentTypes" :key="item.value" :value="item.value">
              {{ item.label }} ({{ item.vacancy_count }})
            </option>
          </select>
        </div>
        <div class="filter-group">
          <label>Опыт</label>
          <select v-model="filters.experience" @change="load">
            <option value="">Любой</option>
            <option value="no">Без опыта</option>
            <option value="1-3">1–3 года</option>
            <option value="3-5">3–5 лет</option>
            <option value="5+">Более 5 лет</option>
          </select>
        </div>
        <div class="filter-group">
          <label>Сортировка</label>
          <select v-model="filters.order" @change="load">
            <option value="-created_at">Новые</option>
            <option value="-salary_from">По зарплате ↓</option>
            <option value="-views_count">По просмотрам</option>
          </select>
        </div>
        <div class="filter-group">
          <label>&nbsp;</label>
          <div class="check-row">
            <input type="checkbox" id="sal" v-model="filters.salary_only" @change="load" />
            <label for="sal" style="font-weight:400;font-size:13px">Только с зарплатой</label>
          </div>
        </div>
        <div class="filter-group">
          <label>&nbsp;</label>
          <div class="check-row">
            <input type="checkbox" id="match-case" v-model="filters.match_case" @change="load" />
            <label for="match-case" style="font-weight:400;font-size:13px">Учитывать регистр</label>
          </div>
        </div>
        <div class="filter-group">
          <label>&nbsp;</label>
          <button class="btn-reset" @click="resetFilters">Сбросить</button>
        </div>
      </div>

      <div class="section-title">
        Подборка вакансий
        <span v-if="!loading" class="count">({{ vacancies.length }})</span>
      </div>

      <div v-if="error" class="error-state">{{ error }}</div>

      <div v-if="loading" class="loading">Загрузка...</div>

      <div v-else-if="vacancies.length === 0" class="empty-state">
        <div class="icon"></div>
        <p>Вакансий не найдено. Попробуйте изменить фильтры.</p>
        <button class="btn-primary" @click="resetFilters">Показать все</button>
      </div>

      <div v-for="v in vacancies" :key="v.id" class="vacancy-card" @click="$router.push(`/vacancies/${v.id}`)">
        <div class="card-left">
          <h3>{{ v.title }}</h3>
          <div class="meta">
            <span>{{ v.company.name }}</span>
            <span v-if="v.company.city">{{ v.company.city }}</span>
            <span>{{ v.views_count }} просмотров</span>
            <span>{{ formatDate(v.created_at) }}</span>
          </div>
          <div class="badges">
            <span class="badge badge-blue">{{ v.employment_type_display }}</span>
            <span class="badge badge-gray">{{ v.experience_display }}</span>
            <span v-if="v.category" class="badge badge-orange">{{ v.category.name }}</span>
          </div>
        </div>
        <div class="card-right">
          <div class="salary">{{ v.salary_range }}</div>
          <span class="text-muted">{{ v.applications_count }} откликов</span>
          <button class="btn-primary btn-sm" @click.stop="$router.push(`/vacancies/${v.id}`)">Подробнее</button>
        </div>
      </div>
    </section>
  </main>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getVacancies, getVacancyOptions } from '../api/index.js'
import heroImage from '../assets/homepage/adventure.png'
import adventureImage from '../assets/homepage/adventure.png'
import moneyImage from '../assets/homepage/money.png'
import skillsImage from '../assets/homepage/skills.png'

const vacancies = ref([])
const categories = ref([])
const cities = ref([])
const employmentTypes = ref([])
const loading = ref(true)
const error = ref('')
const resultsSection = ref(null)
const emptyFilters = () => ({
  search: '',
  city: '',
  category: '',
  employment: '',
  experience: '',
  order: '-created_at',
  salary_only: false,
  match_case: false,
})
const filters = ref(emptyFilters())
const heroBackground = `linear-gradient(180deg, rgba(0, 0, 51, .18), rgba(0, 0, 51, .72)), url(${heroImage})`
const aboutCards = [
  {
    title: 'Найди свою авантюру',
    text: 'Смотри актуальные проекты, сравнивай города, компании и условия, а затем переходи к подробной карточке вакансии.',
    image: adventureImage,
  },
  {
    title: 'Зарабатывай с умом',
    text: 'Фильтруй вакансии по зарплате, занятости и опыту, чтобы быстрее найти предложения с понятной выгодой.',
    image: moneyImage,
  },
  {
    title: 'Прокачай скиллы',
    text: 'Категории и навыки помогают увидеть, какие компетенции чаще всего нужны работодателям прямо сейчас.',
    image: skillsImage,
  },
]

const formatDate = (d) => new Date(d).toLocaleDateString('ru-RU')

const load = async () => {
  loading.value = true
  error.value = ''
  try {
    const params = { ...filters.value }
    if (!params.salary_only) delete params.salary_only
    if (!params.match_case) delete params.match_case
    Object.keys(params).forEach(key => {
      if (params[key] === '') delete params[key]
    })
    const { data } = await getVacancies(params)
    vacancies.value = data
  } catch (e) {
    error.value = 'Не удалось выполнить поиск. Проверьте, что Django-сервер запущен.'
  } finally {
    loading.value = false
  }
}

const performHeroSearch = async () => {
  await load()
  resultsSection.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

const resetFilters = () => {
  filters.value = emptyFilters()
  load()
}

onMounted(async () => {
  const [, options] = await Promise.all([load(), getVacancyOptions()])
  categories.value = options.data.categories
  cities.value = options.data.cities
  employmentTypes.value = options.data.employment_types
})
</script>

<style scoped>
.home-page {
  background: #f7f9fc;
  color: #000033;
}

.hero {
  min-height: 620px;
  padding: 130px 28px 54px;
  text-align: center;
  background-size: cover;
  background-position: center;
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  overflow: hidden;
}
.hero-overlay {
  position: absolute;
  inset: 0;
  backdrop-filter: blur(2px);
}
.hero-content,
.search-box {
  position: relative;
  z-index: 1;
}
.hero h1 {
  color: #ffffff;
  font-size: clamp(56px, 12vw, 132px);
  font-weight: 800;
  line-height: .95;
  margin-bottom: 24px;
  letter-spacing: 0;
}
.hero p {
  color: #ffffff;
  font-size: clamp(18px, 2.2vw, 30px);
  font-weight: 600;
  margin: 0 auto 42px;
  max-width: 920px;
  text-shadow: 0 2px 14px rgba(0, 0, 0, .28);
}
.search-box {
  max-width: 830px;
  width: min(100%, 830px);
  margin: 0 auto;
  display: flex;
  gap: 10px;
  padding: 8px;
  background: #ffffff;
  border-radius: 999px;
  box-shadow: 0 18px 50px rgba(0, 0, 51, .22);
}
.search-box input {
  flex: 1;
  min-width: 0;
  padding: 18px 24px;
  border-radius: 999px;
  border: none;
  font-size: 16px;
  color: #000033;
}
.search-box input:focus { outline: 2px solid #99ccff; }
.search-box button {
  min-width: 148px;
  padding: 16px 30px;
  background: #99ccff;
  color: #000033;
  border: none;
  border-radius: 999px;
  font-size: 16px;
  font-weight: 800;
  cursor: pointer;
  transition: background .2s, transform .2s;
}
.search-box button:hover { background: #7dbcf9; transform: translateY(-1px); }

.about-section {
  max-width: 1180px;
  margin: 0 auto;
  padding: 62px 20px 34px;
}
.section-heading {
  margin-bottom: 30px;
}
.section-heading h2 {
  color: #336699;
  font-size: clamp(34px, 5vw, 64px);
  line-height: 1;
  font-weight: 800;
  margin-bottom: 12px;
}
.section-heading p {
  color: #44556b;
  font-size: 17px;
  max-width: 720px;
}
.about-list {
  display: grid;
  gap: 22px;
}
.about-card {
  min-height: 250px;
  background: #d8eeff;
  border-radius: 6px;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 38%;
  border: 1px solid rgba(51, 102, 153, .18);
}
.about-text {
  padding: 30px 36px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.about-text h3 {
  color: #336699;
  font-size: clamp(24px, 4vw, 46px);
  line-height: 1.05;
  margin-bottom: 16px;
  font-weight: 800;
}
.about-text p {
  color: #1f3855;
  font-size: 17px;
  line-height: 1.55;
  max-width: 610px;
}
.about-card img {
  width: 100%;
  height: 100%;
  min-height: 250px;
  object-fit: cover;
}

.container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }

.filters-panel {
  background: #fff;
  border-radius: 8px;
  padding: 20px 24px;
  margin-bottom: 24px;
  border: 1px solid #e8ecf0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
  align-items: end;
}
.filter-group label { display: block; font-size: 12px; font-weight: 600; color: #6b7280; margin-bottom: 6px; text-transform: uppercase; letter-spacing: .5px; }
.filter-group select, .filter-group input {
  width: 100%; padding: 9px 12px; border: 1.5px solid #e5e7eb; border-radius: 6px; font-size: 14px; background: #fff;
}
.filter-group select:focus, .filter-group input:focus { outline: none; border-color: #336699; }
.check-row { display: flex; gap: 8px; align-items: center; padding: 9px 0; }
.btn-reset { width: 100%; padding: 9px; border: 1.5px solid #e5e7eb; border-radius: 6px; background: #fff; cursor: pointer; font-size: 14px; color: #6b7280; }
.btn-reset:hover { background: #f3f4f6; }

.section-title { font-size: 28px; color: #000033; font-weight: 800; margin-bottom: 16px; }
.count { font-size: 16px; color: #6b7280; font-weight: 500; }

.loading,
.error-state {
  text-align: center;
  padding: 34px 20px;
  color: #6b7280;
  font-size: 16px;
}
.error-state {
  background: #fff1f2;
  border: 1px solid #fecdd3;
  border-radius: 8px;
  color: #be123c;
  margin-bottom: 16px;
}

.empty-state { text-align: center; padding: 60px 20px; color: #9ca3af; }
.empty-state .icon { font-size: 48px; margin-bottom: 12px; }
.empty-state p { font-size: 16px; margin-bottom: 16px; }

.vacancy-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px 24px;
  margin-bottom: 12px;
  border: 1px solid #e8ecf0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  cursor: pointer;
  transition: all .2s;
}
.vacancy-card:hover { border-color: #336699; box-shadow: 0 4px 20px rgba(51,102,153,.14); transform: translateY(-1px); }
.card-left { flex: 1; }
.card-left h3 { font-size: 17px; font-weight: 700; margin-bottom: 8px; color: #000033; }
.meta { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 10px; }
.meta span { font-size: 13px; color: #6b7280; }
.badges { display: flex; gap: 8px; flex-wrap: wrap; }
.badge { display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 600; }
.badge-blue { background: #eff6ff; color: #3b82f6; }
.badge-gray { background: #f3f4f6; color: #6b7280; }
.badge-orange { background: #fff7ed; color: #f97316; }
.card-right { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; flex-shrink: 0; }
.salary { font-size: 18px; font-weight: 700; color: #10b981; }
.text-muted { font-size: 13px; color: #6b7280; }
.btn-primary { background: #333399; color: #fff; border: none; border-radius: 6px; padding: 8px 20px; font-size: 14px; font-weight: 600; cursor: pointer; transition: background .2s; }
.btn-primary:hover { background: #25256f; }
.btn-sm { padding: 6px 14px; font-size: 13px; }

@media (max-width: 760px) {
  .hero {
    min-height: 520px;
    padding: 96px 16px 38px;
  }
  .search-box {
    border-radius: 24px;
    flex-direction: column;
  }
  .search-box button {
    width: 100%;
  }
  .about-card {
    grid-template-columns: 1fr;
  }
  .about-text {
    padding: 24px;
  }
  .about-card img {
    min-height: 210px;
  }
  .vacancy-card {
    align-items: flex-start;
    flex-direction: column;
  }
  .card-right {
    width: 100%;
    align-items: flex-start;
  }
}
</style>
