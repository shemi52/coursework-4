import { ref, computed } from 'vue'
import { getMe, login as apiLogin, logout as apiLogout, register as apiRegister } from '../api/index.js'

const user = ref(null)
const loading = ref(true)

export const useAuth = () => {
  const isAuthenticated = computed(() => !!user.value?.is_authenticated)
  const currentUser = computed(() => user.value)

  const init = async () => {
    try {
      const { data } = await getMe()
      user.value = data
    } catch {
      user.value = { is_authenticated: false }
    } finally {
      loading.value = false
    }
  }

  const login = async (email, password) => {
    const { data } = await apiLogin(email, password)
    user.value = { ...data, is_authenticated: true }
    return data
  }

  const logout = async () => {
    await apiLogout()
    user.value = { is_authenticated: false }
  }

  const register = async (data) => {
    await apiRegister(data)
    return login(data.email, data.password)
  }

  return { user: currentUser, isAuthenticated, loading, init, login, logout, register }
}
