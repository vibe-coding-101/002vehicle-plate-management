import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器：注入 token
request.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器：统一错误处理
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 导出文件等 blob 响应直接返回
    if (response.config.responseType === 'blob') {
      return response
    }
    if (res.code === 200 || res.code === 201) {
      return res
    }
    // 业务错误
    const msg = res.message || '请求失败'
    ElMessage.error(msg)
    return Promise.reject(new Error(msg))
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      const msg = data?.message || '请求失败'

      if (status === 401) {
        // 登录接口的 401 是用户名或密码错误，不跳转
        const isLoginRequest = error.config?.url?.includes('/auth/login')
        if (isLoginRequest) {
          ElMessage.error(msg || '用户名或密码错误')
        } else {
          ElMessage.error('登录已过期，请重新登录')
          sessionStorage.removeItem('token')
          sessionStorage.removeItem('role')
          router.push('/login')
        }
      } else if (status === 403) {
        ElMessage.error('无权限执行此操作')
      } else {
        ElMessage.error(msg)
      }
    } else if (error.code === 'ECONNABORTED') {
      ElMessage.error('请求超时，请稍后重试')
    } else {
      ElMessage.error('网络异常，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default request
