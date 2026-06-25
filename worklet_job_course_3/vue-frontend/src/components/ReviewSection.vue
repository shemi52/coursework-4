<template>
  <section class="reviews-section">
    <div class="reviews-head">
      <div>
        <h2>Отзывы</h2>
        <p v-if="reviews.length">{{ reviews.length }} {{ reviewWord }}</p>
        <p v-else>Отзывов пока нет</p>
      </div>
      <div v-if="reviews.length" class="rating-summary">
        <span class="rating-value">{{ averageRating }}</span>
        <span class="stars" :aria-label="`Средняя оценка ${averageRating} из 5`">
          {{ ratingStars(Math.round(Number(averageRating))) }}
        </span>
      </div>
    </div>

    <div v-if="loading" class="reviews-state">Загрузка отзывов...</div>
    <div v-else-if="loadError" class="reviews-error">{{ loadError }}</div>

    <div v-else class="reviews-layout">
      <div class="reviews-list">
        <article v-for="review in reviews" :key="review.id" class="review-item">
          <div class="review-top">
            <div>
              <strong>{{ review.author_name || 'Пользователь' }}</strong>
              <time>{{ formatDate(review.created_at) }}</time>
            </div>
            <span class="review-stars" :aria-label="`Оценка ${review.rating} из 5`">
              {{ ratingStars(review.rating) }}
            </span>
          </div>
          <p>{{ review.comment }}</p>
        </article>

        <div v-if="reviews.length === 0" class="empty-reviews">
          Станьте первым, кто поделится впечатлением.
        </div>
      </div>

      <form v-if="canReview" class="review-form" @submit.prevent="submitReview">
        <h3>Оставить отзыв</h3>
        <label>Ваша оценка</label>
        <div class="rating-input">
          <button
            v-for="value in 5"
            :key="value"
            type="button"
            :class="{ active: value <= form.rating }"
            :aria-label="`Поставить ${value} из 5`"
            @click="form.rating = value"
          >
            ★
          </button>
        </div>
        <label for="review-comment">Комментарий</label>
        <textarea
          id="review-comment"
          v-model.trim="form.comment"
          rows="5"
          maxlength="1500"
          placeholder="Расскажите о своём опыте"
          required
        ></textarea>
        <div v-if="submitError" class="form-error">{{ submitError }}</div>
        <div v-if="submitSuccess" class="form-success">Отзыв опубликован.</div>
        <button class="submit-review" type="submit" :disabled="submitting || !form.comment">
          {{ submitting ? 'Отправка...' : 'Опубликовать' }}
        </button>
      </form>

      <div v-else class="review-access">
        <strong>{{ accessTitle }}</strong>
        <p>{{ accessText }}</p>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  createCompanyReview,
  createVacancyReview,
  getCompanyReviews,
  getVacancyReviews,
} from '../api/index.js'
import { useAuth } from '../store/auth.js'

const props = defineProps({
  target: {
    type: String,
    required: true,
    validator: value => ['company', 'vacancy'].includes(value),
  },
  targetId: {
    type: [String, Number],
    required: true,
  },
})

const { isAuthenticated, user } = useAuth()
const reviews = ref([])
const loading = ref(true)
const loadError = ref('')
const submitError = ref('')
const submitSuccess = ref(false)
const submitting = ref(false)
const form = reactive({ rating: 5, comment: '' })

const canReview = computed(() => isAuthenticated.value && user.value?.role === 'candidate')
const averageRating = computed(() => {
  if (!reviews.value.length) return '0.0'
  const total = reviews.value.reduce((sum, review) => sum + review.rating, 0)
  return (total / reviews.value.length).toFixed(1)
})
const reviewWord = computed(() => {
  const count = reviews.value.length
  if (count % 10 === 1 && count % 100 !== 11) return 'отзыв'
  if ([2, 3, 4].includes(count % 10) && ![12, 13, 14].includes(count % 100)) return 'отзыва'
  return 'отзывов'
})
const accessTitle = computed(() => isAuthenticated.value ? 'Отзывы доступны соискателям' : 'Войдите как соискатель')
const accessText = computed(() => isAuthenticated.value
  ? 'Работодатель может читать отзывы, но не публиковать их.'
  : 'После входа вы сможете поставить оценку и оставить комментарий.')

const ratingStars = rating => '★'.repeat(rating) + '☆'.repeat(5 - rating)
const formatDate = value => new Date(value).toLocaleDateString('ru-RU')

const loadReviews = async () => {
  loading.value = true
  loadError.value = ''
  try {
    const request = props.target === 'company' ? getCompanyReviews : getVacancyReviews
    const { data } = await request(props.targetId)
    reviews.value = data
  } catch {
    loadError.value = 'Не удалось загрузить отзывы.'
  } finally {
    loading.value = false
  }
}

const submitReview = async () => {
  submitError.value = ''
  submitSuccess.value = false
  if (!form.comment) {
    submitError.value = 'Введите комментарий.'
    return
  }
  submitting.value = true
  try {
    const request = props.target === 'company' ? createCompanyReview : createVacancyReview
    const { data } = await request(props.targetId, {
      rating: form.rating,
      comment: form.comment,
    })
    reviews.value.unshift(data)
    form.rating = 5
    form.comment = ''
    submitSuccess.value = true
  } catch (error) {
    const data = error.response?.data
    submitError.value = data?.detail || Object.values(data || {}).flat().join(' ') || 'Не удалось отправить отзыв.'
  } finally {
    submitting.value = false
  }
}

onMounted(loadReviews)
</script>

<style scoped>
.reviews-section {
  margin-top: 28px;
  padding-top: 28px;
  border-top: 1px solid #dfe6ee;
}
.reviews-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 18px;
}
.reviews-head h2 {
  font-size: 22px;
  font-weight: 800;
  color: #1a1a2e;
}
.reviews-head p {
  margin-top: 4px;
  color: #6b7280;
  font-size: 13px;
}
.rating-summary {
  display: flex;
  align-items: center;
  gap: 10px;
}
.rating-value {
  font-size: 26px;
  font-weight: 800;
  color: #1a1a2e;
}
.stars,
.review-stars {
  color: #e7a500;
  letter-spacing: 0;
}
.reviews-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
  align-items: start;
}
.reviews-list {
  display: grid;
  gap: 10px;
}
.review-item,
.review-form,
.review-access,
.empty-reviews {
  background: #fff;
  border: 1px solid #e1e7ee;
  border-radius: 8px;
}
.review-item {
  padding: 18px;
}
.review-top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 10px;
}
.review-top strong {
  display: block;
  font-size: 14px;
}
.review-top time {
  display: block;
  margin-top: 3px;
  color: #8a94a3;
  font-size: 12px;
}
.review-item p {
  color: #465366;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.review-form,
.review-access {
  padding: 20px;
}
.review-form h3 {
  margin-bottom: 16px;
  font-size: 17px;
}
.review-form label {
  display: block;
  margin: 12px 0 7px;
  color: #4b5563;
  font-size: 13px;
  font-weight: 700;
}
.rating-input {
  display: flex;
  gap: 3px;
  min-height: 38px;
}
.rating-input button {
  width: 38px;
  height: 38px;
  border: 0;
  background: transparent;
  color: #cbd5e1;
  font-size: 27px;
  cursor: pointer;
}
.rating-input button.active,
.rating-input button:hover {
  color: #e7a500;
}
.review-form textarea {
  width: 100%;
  resize: vertical;
  padding: 11px 12px;
  border: 1px solid #ccd5df;
  border-radius: 6px;
  color: #1a1a2e;
  font: inherit;
  font-size: 14px;
}
.review-form textarea:focus {
  outline: 2px solid #99ccff;
  border-color: #336699;
}
.submit-review {
  width: 100%;
  min-height: 42px;
  margin-top: 14px;
  border: 0;
  border-radius: 6px;
  background: #333399;
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}
.submit-review:disabled {
  background: #a7afba;
  cursor: not-allowed;
}
.form-error,
.form-success,
.reviews-error {
  margin-top: 10px;
  padding: 10px;
  border-radius: 6px;
  font-size: 13px;
}
.form-error,
.reviews-error {
  background: #fef2f2;
  color: #b91c1c;
}
.form-success {
  background: #ecfdf5;
  color: #047857;
}
.review-access {
  background: #f8fafc;
}
.review-access strong {
  display: block;
  margin-bottom: 6px;
}
.review-access p,
.reviews-state,
.empty-reviews {
  color: #6b7280;
  font-size: 13px;
  line-height: 1.5;
}
.empty-reviews {
  padding: 22px;
  text-align: center;
}

@media (max-width: 760px) {
  .reviews-layout {
    grid-template-columns: 1fr;
  }
  .reviews-head,
  .review-top {
    align-items: flex-start;
  }
}
</style>
