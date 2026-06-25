<template>
  <div class="container">
    <div class="section-title">Компании</div>

    <div v-if="loading" class="loading">Загрузка...</div>

    <div v-for="c in companies" :key="c.id" class="company-card" @click="$router.push(`/companies/${c.id}`)">
      <div class="logo">
        <img v-if="c.logo_url_full" :src="c.logo_url_full" />
        <span v-else>{{ c.name[0] }}</span>
      </div>
      <div class="info">
        <h3>
          {{ c.name }}
          <span v-if="c.verified" class="badge badge-blue">Верифицирована</span>
          <span v-if="c.is_trusted" class="badge badge-green">Надёжный</span>
        </h3>
        <p v-if="c.city" class="text-muted">{{ c.city }}</p>
        <p v-if="c.description" class="desc">{{ c.description.substring(0,100) }}...</p>
        <div class="stats">
          <span>{{ c.vacancy_count || 0 }} вакансий</span>
          <span v-if="c.avg_salary"> ср. {{ Math.round(c.avg_salary).toLocaleString() }} руб.</span>
        </div>
      </div>
      <button class="btn-primary btn-sm" @click.stop="$router.push(`/companies/${c.id}`)">Открыть</button>
    </div>

    <div v-if="!loading && companies.length === 0" class="empty-state">
      <div class="icon"></div>
      <p>Компаний пока нет.</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getCompanies } from '../api/index.js'

const companies = ref([])
const loading = ref(true)

onMounted(async () => {
  const { data } = await getCompanies()
  companies.value = data
  loading.value = false
})
</script>

<style scoped>
.container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
.section-title { font-size: 22px; font-weight: 800; margin-bottom: 20px; }
.loading { text-align: center; padding: 60px; color: #6b7280; }

.company-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px 24px;
  margin-bottom: 12px;
  border: 1px solid #e8ecf0;
  display: flex;
  align-items: center;
  gap: 20px;
  cursor: pointer;
  transition: all .2s;
}
.company-card:hover { border-color: #4f8ef7; box-shadow: 0 4px 20px rgba(79,142,247,.12); }
.logo { width: 56px; height: 56px; border-radius: 10px; background: #eff6ff; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 800; color: #4f8ef7; flex-shrink: 0; overflow: hidden; }
.logo img { width: 100%; height: 100%; object-fit: cover; }
.info { flex: 1; }
.info h3 { font-size: 16px; font-weight: 700; margin-bottom: 4px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.desc { font-size: 13px; color: #4b5563; margin-top: 4px; }
.stats { display: flex; gap: 20px; margin-top: 8px; }
.stats span { font-size: 13px; color: #6b7280; }
.text-muted { font-size: 13px; color: #6b7280; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 600; }
.badge-blue { background: #eff6ff; color: #3b82f6; }
.badge-green { background: #ecfdf5; color: #10b981; }
.btn-primary { background: #4f8ef7; color: #fff; border: none; border-radius: 8px; padding: 8px 20px; font-size: 14px; font-weight: 600; cursor: pointer; flex-shrink: 0; }
.btn-primary:hover { background: #3a7ae8; }
.btn-sm { padding: 7px 16px; font-size: 13px; }
.empty-state { text-align: center; padding: 60px; color: #9ca3af; }
.empty-state .icon { font-size: 48px; margin-bottom: 12px; }
</style>