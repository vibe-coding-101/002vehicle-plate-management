import request from './request'

// 登录
export function loginApi(data) {
  return request.post('/auth/login', data)
}

// 获取当前用户信息
export function getMeApi() {
  return request.get('/auth/me')
}

// 修改密码
export function changePasswordApi(data) {
  return request.put('/auth/password', data)
}
