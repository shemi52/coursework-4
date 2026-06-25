<template>
  <div>
    <nav class="navbar">
      <router-link class="brand" to="/">Work<span>let</span></router-link>
      <div class="nav-links">
        <router-link to="/">Найти работу</router-link>
        <router-link to="/companies">Компании</router-link>
        <router-link v-if="isAuthenticated" to="/my-applications">Мои отклики</router-link>
        <router-link v-if="isAuthenticated" to="/dashboard" class="nav-cabinet">Кабинет</router-link>
      </div>
      <div class="nav-actions">
        <template v-if="isAuthenticated">
          <span class="user-name">{{ user?.full_name }}</span>
          <button class="btn-outline" @click="handleLogout">Выйти</button>
        </template>
        <template v-else>
          <button class="btn-outline" @click="openLogin">Войти</button>
          <button class="btn-register" @click="openRegistration">Регистрация</button>
        </template>
      </div>
    </nav>

    <router-view :key="$route.fullPath" />

    <footer>
      <div class="footer-inner">
        <span>Worklet</span>
        <span>Платформа для поиска работы</span>
      </div>
    </footer>

    <div v-if="showLogin" class="modal-overlay" @click.self="showLogin = false">
      <div class="login-modal">
        <div class="login-header">
          <h2>{{ authMode === 'login' ? 'Вход в систему' : 'Регистрация' }}</h2>
          <button class="close-btn" @click="showLogin = false">✕</button>
        </div>
        <div class="login-body">
          <div v-if="loginError" class="login-error">{{ loginError }}</div>
          <template v-if="authMode === 'register'">
            <div class="field">
              <label>Роль</label>
              <select v-model="registerForm.role">
                <option value="candidate">Соискатель</option>
                <option value="employer">Работодатель</option>
              </select>
            </div>
            <div class="field">
              <label>Имя</label>
              <input v-model="registerForm.full_name" placeholder="Иван Иванов" />
            </div>
            <div class="field">
              <label>Телефон</label>
              <input v-model="registerForm.phone_number" placeholder="+79990000000" />
            </div>
          </template>
          <div class="field">
            <label>Email</label>
            <input v-model="activeForm.email" type="email" placeholder="you@example.com" />
          </div>
          <div class="field">
            <label>Пароль</label>
            <input v-model="activeForm.password" type="password" placeholder="Не менее 8 символов" />
          </div>
          <button class="login-btn" @click="submitAuth" :disabled="loggingIn">
            {{ loggingIn ? 'Подождите...' : (authMode === 'login' ? 'Войти' : 'Создать аккаунт') }}
          </button>
          <button class="auth-switch" @click="toggleAuthMode">
            {{ authMode === 'login' ? 'Создать аккаунт' : 'Уже есть аккаунт' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useAuth } from './store/auth.js'

const { isAuthenticated, user, init, login, logout, register } = useAuth()
const showLogin = ref(false)
const authMode = ref('login')
const loginForm = ref({ email: '', password: '' })
const registerForm = ref({
  role: 'candidate',
  full_name: '',
  phone_number: '',
  email: '',
  password: '',
})
const loginError = ref('')
const loggingIn = ref(false)
const activeForm = computed(() => authMode.value === 'login' ? loginForm.value : registerForm.value)

const handleLogin = async () => {
  loginError.value = ''
  loggingIn.value = true
  try {
    await login(loginForm.value.email, loginForm.value.password)
    showLogin.value = false
    loginForm.value = { email: '', password: '' }
  } catch (e) {
    loginError.value = e.response?.data?.detail || 'Ошибка входа'
  } finally {
    loggingIn.value = false
  }
}

const handleRegister = async () => {
  const username = registerForm.value.email.split('@')[0]
  await register({ ...registerForm.value, username })
  showLogin.value = false
  registerForm.value = {
    role: 'candidate',
    full_name: '',
    phone_number: '',
    email: '',
    password: '',
  }
}

const submitAuth = async () => {
  loginError.value = ''
  loggingIn.value = true
  try {
    if (authMode.value === 'login') await handleLogin()
    else await handleRegister()
  } catch (e) {
    const data = e.response?.data
    loginError.value = data?.detail || Object.values(data || {}).flat().join(' ') || 'Ошибка'
  } finally {
    loggingIn.value = false
  }
}

const openRegistration = () => {
  authMode.value = 'register'
  loginError.value = ''
  showLogin.value = true
}

const openLogin = () => {
  authMode.value = 'login'
  loginError.value = ''
  showLogin.value = true
}

const toggleAuthMode = () => {
  authMode.value = authMode.value === 'login' ? 'register' : 'login'
  loginError.value = ''
}

const handleLogout = async () => {
  await logout()
}

onMounted(init)
</script>

<style scoped>
.navbar {
  background: rgba(255, 255, 255, .94);
  padding: 0 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 68px;
  position: sticky;
  top: 0;
  z-index: 100;
  border-bottom: 1px solid rgba(0, 0, 51, .08);
  backdrop-filter: blur(12px);
}
.brand { color: #000033; font-size: 23px; font-weight: 800; letter-spacing: 0; text-decoration: none; }
.brand span { color: #336699; }
.nav-links { display: flex; gap: 4px; }
.nav-links a { color: #000033; font-size: 14px; padding: 8px 14px; border-radius: 6px; transition: all .2s; text-decoration: none; font-weight: 600; }
.nav-links a:hover, .nav-links a.router-link-active { color: #336699; background: rgba(153, 204, 255, .34); }
.nav-cabinet { background: rgba(51,51,153,.12) !important; color: #333399 !important;}
.nav-actions { display: flex; gap: 10px; align-items: center; }
.user-name { color: #44556b; font-size: 14px;}
.btn-outline { border: 1.5px solid #333399; color: #333399; background: transparent; padding: 8px 18px; border-radius: 6px; font-size: 14px; font-weight: 700; cursor: pointer; transition: all .2s; }
.btn-outline:hover { background: #333399; color: #fff; }
.btn-register { border: none; color: #fff; background: #333399; padding: 9px 18px; border-radius: 6px; font-size: 14px; font-weight: 700; cursor: pointer; }
.btn-register:hover { background: #25256f; }
footer { background: #000033; color: #c4d8ef; padding: 28px 40px; margin-top: 60px; }
.footer-inner { max-width: 1100px; margin: 0 auto; display: flex; justify-content: space-between; font-size: 14px; }

.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.6); display: flex; align-items: center; justify-content: center; z-index: 999; }
.login-modal { background: #fff; border-radius: 16px; width: 400px; overflow: hidden; }
.login-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px; border-bottom: 1px solid #e5e7eb; }
.login-header h2 { font-size: 18px; font-weight: 800; color: #1a1a2e; }
.close-btn { background: none; border: none; font-size: 18px; cursor: pointer; color: #9ca3af; padding: 4px 8px; border-radius: 6px; }
.close-btn:hover { background: #f3f4f6; }
.login-body { padding: 24px; }
.login-error { background: #fef2f2; color: #dc2626; padding: 12px; border-radius: 8px; font-size: 14px; margin-bottom: 16px; }
.field { margin-bottom: 16px; }
.field label { display: block; font-size: 12px; font-weight: 600; color: #6b7280; margin-bottom: 6px; text-transform: uppercase; letter-spacing: .4px; }
.field input, .field select { width: 100%; padding: 10px 14px; border: 1.5px solid #e5e7eb; border-radius: 8px; font-size: 14px; color: #1a1a2e; background: #fff; }
.field input:focus, .field select:focus { outline: none; border-color: #336699; }
.login-btn { width: 100%; padding: 12px; background: #333399; color: #fff; border: none; border-radius: 8px; font-size: 15px; font-weight: 600; cursor: pointer; margin-bottom: 14px; }
.login-btn:hover { background: #25256f; }
.login-btn:disabled { background: #9ca3af; cursor: not-allowed; }
.login-hint { font-size: 13px; color: #6b7280; text-align: center; }
.login-hint a { color: #333399; }
.auth-switch { width: 100%; border: none; background: transparent; color: #333399; font-size: 13px; cursor: pointer; }

@media (max-width: 760px) {
  .navbar {
    height: auto;
    padding: 14px 18px;
    flex-wrap: wrap;
    gap: 12px;
  }
  .nav-links {
    width: 100%;
    overflow-x: auto;
  }
  .footer-inner {
    gap: 8px;
    flex-direction: column;
  }
}
</style>
