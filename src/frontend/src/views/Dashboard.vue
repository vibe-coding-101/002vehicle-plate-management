<template>
  <div class="dashboard" v-loading="loading">
    <!-- 车位概览 -->
    <div class="overview-grid">
      <div class="overview-card">
        <div class="label">
          <el-icon color="#7C3AED"><Tickets /></el-icon>
          录入车牌
        </div>
        <div class="value">{{ overview.plateCount ?? 0 }}<span> 辆</span></div>
        <div class="sub">已登记车辆总数</div>
      </div>

      <div class="overview-card">
        <div class="label">
          <el-icon color="#2563EB"><Van /></el-icon>
          在场车辆
        </div>
        <div class="value">
          {{ overview.occupiedSpots }}
          <span>/ {{ overview.totalSpots }} 车位</span>
        </div>
        <div class="progress-bar">
          <div
            class="fill fill-blue"
            :style="{ width: (overview.occupancyRate * 100) + '%' }"
          />
        </div>
        <div class="detail-row">
          <div class="detail-item">
            <div class="dot dot-blue" />
            月租 <strong>{{ overview.monthlyIn }}</strong>
          </div>
          <div class="detail-item">
            <div class="dot dot-amber" />
            临时 <strong>{{ overview.temporaryIn }}</strong>
          </div>
          <div class="detail-item">
            空余 <strong>{{ overview.availableSpots }}</strong>
          </div>
        </div>
      </div>

      <div class="overview-card">
        <div class="label">
          <el-icon color="#D97706"><Money /></el-icon>
          当月收入
        </div>
        <div class="value">
          {{ formatMoney(revenue.currentMonth?.totalIncome) }}
          <span>元</span>
        </div>
        <div class="sub">
          临时停车 <strong>{{ formatMoney(revenue.currentMonth?.temporaryIncome) }}元</strong>
          &middot;
          月租收入 <strong>{{ formatMoney(revenue.currentMonth?.monthlyIncome) }}元</strong>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-grid">
      <!-- 高峰时段折线图 -->
      <div class="chart-card">
        <div class="chart-header">
          <div class="chart-title">高峰时段分析</div>
          <div class="chart-tabs">
            <button
              :class="['chart-tab', { active: peakDays === 7 }]"
              @click="peakDays = 7; fetchPeakHours()"
            >近7天</button>
            <button
              :class="['chart-tab', { active: peakDays === 30 }]"
              @click="peakDays = 30; fetchPeakHours()"
            >近30天</button>
          </div>
        </div>
        <div ref="peakChartRef" class="chart-container" />
      </div>

      <!-- 收入统计柱状图 -->
      <div class="chart-card">
        <div class="chart-header">
          <div class="chart-title">收入统计</div>
          <div class="chart-header-controls">
            <el-date-picker
              v-model="revenueRange"
              type="monthrange"
              range-separator="~"
              start-placeholder="开始月份"
              end-placeholder="结束月份"
              value-format="YYYY-MM"
              style="width: 240px"
              :clearable="true"
              @change="handleRevenueRangeChange"
            />
          </div>
        </div>
        <div ref="revenueChartRef" class="chart-container" />
        <div class="income-summary">
          <div class="income-item">
            <div class="ilabel">当月临时收入</div>
            <div class="ivalue">{{ formatMoney(revenue.currentMonth?.temporaryIncome) }} <span class="unit">元</span></div>
          </div>
          <div class="income-item">
            <div class="ilabel">当月月租收入</div>
            <div class="ivalue">{{ formatMoney(revenue.currentMonth?.monthlyIncome) }} <span class="unit">元</span></div>
          </div>
          <div class="income-item">
            <div class="ilabel">当月合计</div>
            <div class="ivalue" style="color:#2563EB">{{ formatMoney(revenue.currentMonth?.totalIncome) }} <span class="unit">元</span></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { Van, Money, Tickets } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getParkingOverviewApi, getPeakHoursApi, getRevenueApi } from '../api/stats'

const loading = ref(false)
const overview = ref({
  totalSpots: 0,
  plateCount: 0,
  occupiedSpots: 0,
  availableSpots: 0,
  occupancyRate: 0,
  monthlyIn: 0,
  temporaryIn: 0
})
const revenue = ref({
  currentMonth: { temporaryIncome: 0, monthlyIncome: 0, totalIncome: 0 },
  monthlyTrend: []
})
const revenueRange = ref(null)
const peakDays = ref(7)
const peakChartRef = ref(null)
const revenueChartRef = ref(null)
let peakChart = null
let revenueChart = null
let refreshTimer = null

function formatMoney(val) {
  if (val == null) return '0'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })
}

async function fetchOverview() {
  try {
    const res = await getParkingOverviewApi()
    overview.value = res.data
  } catch { /* handled by interceptor */ }
}

async function fetchPeakHours() {
  try {
    const res = await getPeakHoursApi({ days: peakDays.value, tzOffset: new Date().getTimezoneOffset() })
    await nextTick()
    renderPeakChart(res.data)
  } catch { /* handled by interceptor */ }
}

function handleRevenueRangeChange() {
  fetchRevenue()
}

async function fetchRevenue() {
  try {
    const params = {}
    if (revenueRange.value && revenueRange.value.length === 2) {
      params.startMonth = revenueRange.value[0]
      params.endMonth = revenueRange.value[1]
    }
    const res = await getRevenueApi(params)
    revenue.value = res.data
    await nextTick()
    renderRevenueChart(res.data)
  } catch { /* handled by interceptor */ }
}

function renderPeakChart(data) {
  if (!peakChart && peakChartRef.value) {
    peakChart = echarts.init(peakChartRef.value)
  }
  if (!peakChart) return

  const hours = data.hours || []
  const topSet = new Set((data.topPeakHours || []).map(t => t.hour))

  peakChart.setOption({
    tooltip: {
      trigger: 'axis',
      formatter: '{b}时<br/>平均进场: {c} 辆'
    },
    grid: { top: 24, right: 24, bottom: 40, left: 56 },
    xAxis: {
      type: 'category',
      data: hours.map(h => h.hour),
      axisLabel: { formatter: '{value}时', margin: 12 },
      boundaryGap: false
    },
    yAxis: {
      type: 'value',
      name: '辆',
      nameLocation: 'middle',
      nameGap: 40,
      splitLine: { lineStyle: { color: '#F1F5F9' } }
    },
    series: [{
      type: 'line',
      data: hours.map(h => ({
        value: h.avgCount,
        itemStyle: topSet.has(h.hour) ? { color: '#2563EB', borderWidth: 2, borderColor: '#fff' } : {}
      })),
      smooth: true,
      areaStyle: { color: 'rgba(37,99,235,0.08)' },
      lineStyle: { color: '#2563EB', width: 2.5 },
      itemStyle: { color: '#2563EB' },
      symbolSize: (val, params) => topSet.has(hours[params.dataIndex]?.hour) ? 8 : 0,
      markPoint: {
        data: (data.topPeakHours || []).map((t, i) => ({
          coord: [t.hour, t.avgCount],
          name: `Top${i + 1}`,
          itemStyle: { color: '#2563EB' }
        })),
        symbol: 'pin',
        symbolSize: 40,
        label: { fontSize: 10, color: '#fff' }
      }
    }]
  })
}

function renderRevenueChart(data) {
  if (!revenueChart && revenueChartRef.value) {
    revenueChart = echarts.init(revenueChartRef.value)
  }
  if (!revenueChart) return

  const trend = data.monthlyTrend || []
  const months = trend.map(t => t.month.slice(5))

  revenueChart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' }
    },
    legend: {
      data: ['临时停车收入', '月租收入'],
      bottom: 0
    },
    grid: { top: 24, right: 24, bottom: 48, left: 64 },
    xAxis: {
      type: 'category',
      data: months,
      axisLabel: { margin: 14 }
    },
    yAxis: {
      type: 'value',
      name: '元',
      nameLocation: 'middle',
      nameGap: 48,
      splitLine: { lineStyle: { color: '#F1F5F9' } }
    },
    series: [
      {
        name: '临时停车收入',
        type: 'bar',
        data: trend.map(t => t.temporaryIncome),
        itemStyle: { color: '#3B82F6', borderRadius: [4, 4, 0, 0] },
        barWidth: 20
      },
      {
        name: '月租收入',
        type: 'bar',
        data: trend.map(t => t.monthlyIncome),
        itemStyle: { color: '#10B981', borderRadius: [4, 4, 0, 0] },
        barWidth: 20
      }
    ]
  })
}

function handleResize() {
  peakChart?.resize()
  revenueChart?.resize()
}

async function loadAll() {
  loading.value = true
  await Promise.all([fetchOverview(), fetchPeakHours(), fetchRevenue()])
  loading.value = false
}

onMounted(() => {
  loadAll()
  // 每 30 秒刷新车位概览
  refreshTimer = setInterval(fetchOverview, 30000)
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  if (refreshTimer) clearInterval(refreshTimer)
  peakChart?.dispose()
  revenueChart?.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.overview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.overview-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.overview-card .label {
  font-size: 13px;
  color: #64748B;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.overview-card .value {
  font-size: 32px;
  font-weight: 700;
  color: #0F172A;
  line-height: 1.2;
}

.overview-card .value span {
  font-size: 16px;
  font-weight: 400;
  color: #64748B;
}

.overview-card .sub {
  font-size: 13px;
  color: #64748B;
  margin-top: 8px;
}

.overview-card .sub strong {
  color: #0F172A;
  font-weight: 600;
}

.progress-bar {
  margin-top: 12px;
  height: 8px;
  background: #E2E8F0;
  border-radius: 4px;
  overflow: hidden;
}

.progress-bar .fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.5s;
}

.fill-blue { background: linear-gradient(90deg, #2563EB, #3B82F6); }
.fill-green { background: linear-gradient(90deg, #059669, #10B981); }

.detail-row {
  display: flex;
  gap: 16px;
  margin-top: 8px;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #64748B;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot-blue { background: #2563EB; }
.dot-amber { background: #F59E0B; }

.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.chart-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.chart-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.chart-title {
  font-size: 15px;
  font-weight: 600;
  color: #0F172A;
}

.chart-tabs {
  display: flex;
  gap: 4px;
  background: #F1F5F9;
  border-radius: 6px;
  padding: 2px;
}

.chart-tab {
  padding: 4px 12px;
  font-size: 12px;
  color: #64748B;
  border-radius: 4px;
  cursor: pointer;
  border: none;
  background: none;
  font-family: inherit;
}

.chart-tab.active {
  background: #fff;
  color: #0F172A;
  font-weight: 500;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.chart-container {
  height: 300px;
}

.income-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-top: 16px;
}

.income-item {
  text-align: center;
  padding: 12px;
  background: #F8FAFC;
  border-radius: 8px;
}

.income-item .ilabel {
  font-size: 12px;
  color: #64748B;
  margin-bottom: 4px;
}

.income-item .ivalue {
  font-size: 18px;
  font-weight: 700;
  color: #0F172A;
}

.income-item .ivalue .unit {
  font-size: 12px;
  font-weight: 400;
  color: #64748B;
}

@media (max-width: 1023px) {
  .overview-grid { grid-template-columns: repeat(2, 1fr); }
  .charts-grid { grid-template-columns: 1fr; }
}

@media (max-width: 767px) {
  .overview-grid { grid-template-columns: 1fr; }
  .income-summary { grid-template-columns: 1fr; }
}
</style>
