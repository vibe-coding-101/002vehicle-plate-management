import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { loginApi, getMeApi, changePasswordApi } from '../api/auth'

const user = ref(null)

export function useAuth() {
  const router = useRouter()

  const isLoggedIn = computed(() => !!sessionStorage.getItem('token'))

  function getToken() {
    return sessionStorage.getItem('token')
  }

  function getRole() {
    return sessionStorage.getItem('role')
  }

  const isAdmin = computed(() => getRole() === 'admin')

  async function login(username, password) {
    const res = await loginApi({ username, password })
    const { token, role } = res.data
    sessionStorage.setItem('token', token)
    if (role) {
      sessionStorage.setItem('role', role)
    }
    return res.data
  }

  async function fetchUser() {
    try {
      const res = await getMeApi()
      user.value = res.data
      if (res.data?.role) {
        sessionStorage.setItem('role', res.data.role)
      }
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
    sessionStorage.removeItem('token')
    sessionStorage.removeItem('role')
    user.value = null
    router.push('/login')
  }

  return {
    user,
    isLoggedIn,
    isAdmin,
    getToken,
    getRole,
    login,
    fetchUser,
    changePassword,
    logout
  }
}
