import request from './request'

// 获取用户列表
export function getUsersApi() {
  return request.get('/users')
}

// 创建用户
export function createUserApi(data) {
  return request.post('/users', data)
}

// 更新用户角色
export function updateUserRoleApi(id, data) {
  return request.put(`/users/${id}/role`, data)
}

// 重置用户密码
export function resetUserPasswordApi(id, data) {
  return request.put(`/users/${id}/password`, data)
}

export function toggleUserStatusApi(id, data) {
  return request.put(`/users/${id}/status`, data)
}
