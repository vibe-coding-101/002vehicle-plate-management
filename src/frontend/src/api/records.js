import request from './request'

// 获取进出记录列表
export function getRecordsApi(params) {
  return request.get('/records', { params })
}

// 登记进场
export function createRecordApi(data) {
  return request.post('/records', data)
}

// 登记出场
export function exitRecordApi(id, data) {
  return request.put(`/records/${id}/exit`, data)
}

// 按车牌登记出场
export function exitRecordByPlateApi(data) {
  return request.post('/records/exit', data)
}

// 导出进出记录 CSV
export function exportRecordsApi(params) {
  return request.get('/records/export', {
    params,
    responseType: 'blob'
  })
}

// 检查车牌在场状态
export function checkInStatusApi(params) {
  return request.get('/records/check-in', { params })
}
