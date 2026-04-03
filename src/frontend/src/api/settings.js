import request from './request'

// 获取系统设置
export function getSettingsApi() {
  return request.get('/settings')
}

// 更新系统设置
export function updateSettingsApi(data) {
  return request.put('/settings', data)
}
