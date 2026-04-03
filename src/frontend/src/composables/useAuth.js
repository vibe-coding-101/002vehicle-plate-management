import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { loginApi, getMeApi, changePasswordApi } from '../api/auth'

const user = ref(null)

export function useAuth() {
  const router = useRouter()

  const isLoggedIn = computed(() => !!localStorage.getItem('token'))

  function getToken() {
    return localStorage.getItem('token')
  }

  async function login(username, password) {
    const res = await loginApi({ username, password })
    const { token } = res.data
    localStorage.setItem('token', token)
    return res.data
  }

  async function fetchUser() {
    try {
      const res = await getMeApi()
      user.value = res.data
      return res.data
    } catch {
      user.value = null
      return null
    }
  }

  async function changePassword(currentPassword, newPassword, confirmPassword) {
    return changePasswordApi({ currentPassword, newPassword, confirmPassword })
  }

  function logout() {
    localStorage.removeItem('token')
    user.value = null
    router.push('/login')
  }

  return {
    user,
    isLoggedIn,
    getToken,
    login,
    fetchUser,
    changePassword,
    logout
  }
}
