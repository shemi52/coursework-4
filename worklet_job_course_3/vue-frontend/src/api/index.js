import axios from 'axios'

function getCookie(name) {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? match[2] : null
}

const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
})

api.interceptors.request.use(config => {
  const csrf = getCookie('csrftoken')
  if (csrf) config.headers['X-CSRFToken'] = csrf
  return config
})

export const login = (email, password) => api.post('/auth/login/', { email, password })
export const register = (data) => api.post('/auth/register/', data)
export const logout = () => api.post('/auth/logout/')
export const getMe = () => api.get('/auth/me/')

export const getVacancies = (params) => api.get('/vacancies/', { params })
export const getVacancyOptions = () => api.get('/vacancies/options/')
export const getVacancy = (id) => api.get(`/vacancies/${id}/`)
export const createVacancy = (data) => api.post('/vacancies/create/', data)
export const updateVacancy = (id, data) => api.put(`/vacancies/${id}/edit/`, data)
export const deleteVacancy = (id) => api.delete(`/vacancies/${id}/edit/`)
export const getVacancyApplications = (id) => api.get(`/vacancies/${id}/applications/`)

export const getCompanies = () => api.get('/companies/')
export const getCompany = (id) => api.get(`/companies/${id}/`)
export const getCompanyReviews = (id) => api.get(`/companies/${id}/reviews/`)
export const createCompanyReview = (id, data) => api.post(`/companies/${id}/reviews/`, data)
export const createCompany = (data) => {
  const fd = new FormData()
  Object.keys(data).forEach(k => { if (data[k] !== null && data[k] !== '') fd.append(k, data[k]) })
  return api.post('/companies/create/', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export const updateCompany = (id, data) => {
  const fd = new FormData()
  Object.keys(data).forEach(k => { if (data[k] !== null && data[k] !== '') fd.append(k, data[k]) })
  return api.put(`/companies/${id}/edit/`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export const deleteCompany = (id) => api.delete(`/companies/${id}/edit/`)
export const getVacancyReviews = (id) => api.get(`/vacancies/${id}/reviews/`)
export const createVacancyReview = (id, data) => api.post(`/vacancies/${id}/reviews/`, data)

export const getApplications = (params) => api.get('/applications/', { params })
export const applyToVacancy = (id, data) => {
  const fd = new FormData()
  Object.keys(data).forEach(k => { if (data[k]) fd.append(k, data[k]) })
  return api.post(`/vacancies/${id}/apply/`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export const deleteApplication = (id) => api.delete(`/applications/${id}/`)
export const updateApplicationStatus = (id, st) => api.put(`/applications/${id}/status/`, { status: st })

export const getMyVacancies = () => api.get('/my/vacancies/')
export const getMyCompanies = () => api.get('/my/companies/')
export const getCategories = () => api.get('/categories/')
