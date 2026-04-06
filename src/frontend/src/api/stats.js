import request from './request'

// 实时车位概览
export function getParkingOverviewApi() {
  return request.get('/stats/parking-overview')
}

// 高峰时段分析
export function getPeakHoursApi(params) {
  return request.get('/stats/peak-hours', { params })
}

// 收入统计
export function getRevenueApi(params) {
  return request.get('/stats/revenue', { params })
}
