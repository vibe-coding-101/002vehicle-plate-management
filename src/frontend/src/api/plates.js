import request from './request'

// 获取车牌列表
export function getPlatesApi(params) {
  return request.get('/plates', { params })
}

// 获取车牌详情
export function getPlateDetailApi(id) {
  return request.get(`/plates/${id}`)
}

// 新增车牌
export function createPlateApi(data) {
  return request.post('/plates', data)
}

// 编辑车牌
export function updatePlateApi(id, data) {
  return request.put(`/plates/${id}`, data)
}

// 删除车牌
export function deletePlateApi(id) {
  return request.delete(`/plates/${id}`)
}

// 批量删除车牌
export function batchDeletePlatesApi(ids) {
  return request.post('/plates/batch-delete', ids)
}

// 搜索车牌（自动补全）
export function searchPlatesApi(params) {
  return request.get('/plates/search', { params })
}
