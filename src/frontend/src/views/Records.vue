<template>
  <div class="records-page">
    <!-- 筛选栏 -->
    <div class="filter-bar">
      <label>进场时间</label>
      <el-date-picker
        v-model="entryDateRange"
        type="daterange"
        range-separator="~"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        style="width: 260px"
        :clearable="true"
      />
      <label>出场时间</label>
      <el-date-picker
        v-model="exitDateRange"
        type="daterange"
        range-separator="~"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        style="width: 260px"
        :clearable="true"
      />
      <label>车牌号</label>
      <el-input v-model="filters.plateNumber" placeholder="输入车牌号" clearable style="width: 130px" />
      <label>类型</label>
      <el-select v-model="filters.vehicleType" placeholder="全部" clearable style="width: 100px">
        <el-option label="月租" value="monthly" />
        <el-option label="临时" value="temporary" />
        <el-option label="未登记" value="unregistered" />
      </el-select>
      <label>状态</label>
      <el-select v-model="filters.status" placeholder="全部" clearable style="width: 100px">
        <el-option label="在场" value="in" />
        <el-option label="已离场" value="out" />
      </el-select>
      <el-button type="primary" size="small" @click="handleSearch">查询</el-button>
      <el-button size="small" @click="resetFilters">重置</el-button>
    </div>

    <!-- 操作栏 -->
    <div class="toolbar">
      <div style="font-size: 13px; color: #64748B">共 {{ total }} 条记录</div>
      <div class="toolbar-right">
        <el-button @click="handleExport">
          <el-icon><Download /></el-icon>
          导出 CSV
        </el-button>
        <el-button type="warning" plain @click="openExitDialog">
          登记出场
        </el-button>
        <el-button type="primary" @click="openEntryDialog">
          <el-icon><Plus /></el-icon>
          登记进场
        </el-button>
      </div>
    </div>

    <!-- 表格 -->
    <div class="table-card">
      <el-table
        :data="tableData"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无进出记录"
      >
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="plateNumber" label="车牌号" min-width="110">
          <template #default="{ row }">
            <span class="plate-num">{{ row.plateNumber }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="vehicleType" label="车辆类型" width="90">
          <template #default="{ row }">
            <el-tag
              :type="vehicleTypeTag(row.vehicleType)"
              round
              size="small"
            >{{ vehicleTypeLabel(row.vehicleType) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="entryTime" label="进场时间" min-width="160">
          <template #default="{ row }">{{ formatTime(row.entryTime) }}</template>
        </el-table-column>
        <el-table-column prop="exitTime" label="出场时间" min-width="160">
          <template #default="{ row }">{{ row.exitTime ? formatTime(row.exitTime) : '-' }}</template>
        </el-table-column>
        <el-table-column label="停留时长" min-width="110">
          <template #default="{ row }">{{ row.durationMinutes != null ? formatDuration(row.durationMinutes) : '-' }}</template>
        </el-table-column>
        <el-table-column label="应收金额" width="100">
          <template #default="{ row }">
            <span v-if="row.status === 'out'">{{ row.fee?.toFixed(2) }} 元</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'in' ? 'success' : 'info'" round size="small">
              {{ row.status === 'in' ? '在场' : '已离场' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="fetchList"
          @size-change="fetchList"
        />
      </div>
    </div>

    <!-- 登记进场弹窗 -->
    <el-dialog v-model="entryDialogVisible" title="登记进场" width="480px" destroy-on-close>
      <el-form ref="entryFormRef" :model="entryForm" label-width="80px">
        <el-form-item label="车牌号" prop="plateNumber" :rules="entryPlateRules">
          <el-autocomplete
            v-model="entryForm.plateNumber"
            :fetch-suggestions="queryPlates"
            placeholder="请输入车牌号，如：京A12345"
            style="width: 100%"
            @select="onPlateSelect"
          />
        </el-form-item>
        <el-form-item label="车辆类型">
          <div class="info-text">{{ entryForm.vehicleTypeLabel || '输入车牌号后自动识别' }}</div>
        </el-form-item>
        <el-form-item label="进场时间">
          <el-date-picker
            v-model="entryForm.entryTime"
            type="datetime"
            placeholder="默认当前时间"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="entryDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleEntry">确认进场</el-button>
      </template>
    </el-dialog>

    <!-- 登记出场弹窗 -->
    <el-dialog v-model="exitDialogVisible" title="登记出场" width="480px" destroy-on-close>
      <el-form label-width="80px">
        <el-form-item label="车牌号">
          <div class="exit-query">
            <el-input
              v-model="exitForm.plateNumber"
              placeholder="请输入车牌号，如：京A12345"
              @input="handleExitPlateInput"
            />
            <el-button :disabled="!exitForm.plateNumber.trim()" @click="loadActiveRecord">
              查询在场记录
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="出场时间">
          <el-date-picker
            v-model="exitForm.exitTime"
            type="datetime"
            placeholder="默认当前时间"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <div v-if="exitForm.entryTime" class="exit-info">
        <div class="info-row">
          <span class="info-label">车牌号</span>
          <span class="info-value">{{ exitForm.plateNumber }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">车辆类型</span>
          <span class="info-value">{{ vehicleTypeLabel(exitForm.vehicleType) }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">进场时间</span>
          <span class="info-value">{{ formatTime(exitForm.entryTime) }}</span>
        </div>
      </div>
      <div v-else class="exit-empty">
        请输入车牌号并查询在场记录
      </div>
      <template #footer>
        <el-button @click="exitDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleExit">确认出场</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, watch, onMounted } from 'vue'
import { Download, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getRecordsApi, createRecordApi, exitRecordByPlateApi, exportRecordsApi, checkInStatusApi } from '../api/records'
import { searchPlatesApi } from '../api/plates'

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const entryDateRange = ref(null)
const exitDateRange = ref(null)
const filters = reactive({
  plateNumber: '',
  vehicleType: '',
  status: ''
})

// 进场弹窗
const entryDialogVisible = ref(false)
const entryFormRef = ref(null)
const entryForm = reactive({
  plateNumber: '',
  entryTime: null,
  vehicleTypeLabel: ''
})

// 出场弹窗
const exitDialogVisible = ref(false)
const exitForm = reactive({
  plateNumber: '',
  vehicleType: '',
  entryTime: '',
  exitTime: null,
  checkedPlateNumber: ''
})

const PLATE_RE = /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$/

function validatePlate(rule, value, callback) {
  if (!value || !value.trim()) {
    callback(new Error('请输入车牌号'))
  } else if (!PLATE_RE.test(value.trim().toUpperCase())) {
    callback(new Error('车牌号格式不正确，如：京A12345'))
  } else {
    callback()
  }
}

const entryPlateRules = [
  { required: true, validator: validatePlate, trigger: 'blur' }
]

function vehicleTypeLabel(type) {
  const map = { monthly: '月租', temporary: '临时', unregistered: '未登记', registered: '临时' }
  return map[type] || type || '-'
}

function vehicleTypeTag(type) {
  const map = { monthly: '', temporary: 'warning', unregistered: 'danger' }
  return map[type] || 'info'
}

function formatTime(str) {
  if (!str) return '-'
  const d = new Date(str)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function formatDuration(minutes) {
  if (minutes == null) return '-'
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h > 0) return `${h}小时${m > 0 ? m + '分' : ''}`
  return `${m}分钟`
}

function normalizePlateNumber(value) {
  return value?.trim().toUpperCase() || ''
}

function handleSearch() {
  page.value = 1
  fetchList()
}

function resetFilters() {
  entryDateRange.value = null
  exitDateRange.value = null
  filters.plateNumber = ''
  filters.vehicleType = ''
  filters.status = ''
  page.value = 1
  fetchList()
}

function getFilterParams() {
  const params = {
    page: page.value,
    pageSize: pageSize.value
  }
  if (entryDateRange.value && entryDateRange.value.length === 2) {
    params.entryStartDate = entryDateRange.value[0]
    params.entryEndDate = entryDateRange.value[1]
  }
  if (exitDateRange.value && exitDateRange.value.length === 2) {
    params.exitStartDate = exitDateRange.value[0]
    params.exitEndDate = exitDateRange.value[1]
  }
  if (filters.plateNumber.trim()) params.plateNumber = filters.plateNumber.trim()
  if (filters.vehicleType) params.vehicleType = filters.vehicleType
  if (filters.status) params.status = filters.status
  return params
}

async function fetchList() {
  loading.value = true
  try {
    const res = await getRecordsApi(getFilterParams())
    tableData.value = res.data.list
    total.value = res.data.total
  } catch { /* handled */ }
  loading.value = false
}

// 车牌自动补全
async function queryPlates(queryString, cb) {
  if (!queryString || queryString.length < 1) {
    cb([])
    return
  }
  try {
    const res = await searchPlatesApi({ q: queryString })
    const items = (res.data || []).map(p => ({
      value: p.plateNumber,
      ...p
    }))
    cb(items)
  } catch {
    cb([])
  }
}

function onPlateSelect(item) {
  entryForm.vehicleTypeLabel = vehicleTypeLabel(item.vehicleType)
}

function openEntryDialog() {
  entryForm.plateNumber = ''
  entryForm.entryTime = null
  entryForm.vehicleTypeLabel = ''
  entryDialogVisible.value = true
}

async function handleEntry() {
  if (!entryForm.plateNumber?.trim()) {
    ElMessage.warning('请输入车牌号')
    return
  }

  submitting.value = true
  try {
    const data = { plateNumber: normalizePlateNumber(entryForm.plateNumber) }
    if (entryForm.entryTime) {
      data.entryTime = new Date(entryForm.entryTime).toISOString()
    }
    await createRecordApi(data)
    ElMessage.success('进场登记成功')
    entryDialogVisible.value = false
    fetchList()
  } catch (err) {
    // 409: 存在未出场记录
    if (err.response?.status === 409) {
      try {
        await ElMessageBox.confirm(
          '该车牌存在未出场记录，是否确认重复进场？',
          '重复进场警告',
          { confirmButtonText: '确认进场', cancelButtonText: '取消', type: 'warning' }
        )
      } catch {
        submitting.value = false
        return
      }
    }
  }
  submitting.value = false
}

function resetExitForm() {
  exitForm.plateNumber = ''
  exitForm.vehicleType = ''
  exitForm.entryTime = ''
  exitForm.exitTime = null
  exitForm.checkedPlateNumber = ''
}

function openExitDialog() {
  resetExitForm()
  exitDialogVisible.value = true
}

function handleExitPlateInput(value) {
  const normalizedValue = normalizePlateNumber(value)
  if (normalizedValue !== exitForm.checkedPlateNumber) {
    exitForm.vehicleType = ''
    exitForm.entryTime = ''
    exitForm.checkedPlateNumber = ''
  }
}

async function loadActiveRecord() {
  const plateNumber = normalizePlateNumber(exitForm.plateNumber)
  if (!plateNumber) {
    ElMessage.warning('请输入车牌号')
    return false
  }

  exitForm.plateNumber = plateNumber

  try {
    const res = await checkInStatusApi({ plateNumber })
    if (!res.data.hasActiveRecord || !res.data.record) {
      exitForm.vehicleType = ''
      exitForm.entryTime = ''
      exitForm.checkedPlateNumber = ''
      ElMessage.warning('该车牌当前无在场记录')
      return false
    }

    exitForm.vehicleType = res.data.record.vehicleType
    exitForm.entryTime = res.data.record.entryTime
    exitForm.checkedPlateNumber = plateNumber
    return true
  } catch {
    return false
  }
}

async function handleExit() {
  const plateNumber = normalizePlateNumber(exitForm.plateNumber)
  if (!plateNumber) {
    ElMessage.warning('请输入车牌号')
    return
  }

  if (plateNumber !== exitForm.checkedPlateNumber) {
    const loaded = await loadActiveRecord()
    if (!loaded) return
  }

  submitting.value = true
  try {
    const data = { plateNumber }
    if (exitForm.exitTime) {
      data.exitTime = new Date(exitForm.exitTime).toISOString()
    }
    const res = await exitRecordByPlateApi(data)
    const result = res.data
    const feeText = result.fee != null ? `，费用 ${result.fee.toFixed(2)} 元` : ''
    ElMessage.success(`出场登记成功${feeText}`)
    exitDialogVisible.value = false
    resetExitForm()
    fetchList()
  } catch { /* handled */ }
  submitting.value = false
}

async function handleExport() {
  if (total.value === 0) {
    ElMessage.warning('当前筛选条件下无数据可导出')
    return
  }
  try {
    await ElMessageBox.confirm(
      `将导出当前筛选条件下的 ${total.value} 条记录为 CSV 文件`,
      '确认导出数据？',
      { confirmButtonText: '确认导出', cancelButtonText: '取消', type: 'info' }
    )

    const params = getFilterParams()
    delete params.page
    delete params.pageSize
    params.tzOffset = new Date().getTimezoneOffset()
    const response = await exportRecordsApi(params)
    // 从 response header 获取文件名
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const disposition = response.headers['content-disposition']
    const filename = disposition
      ? decodeURIComponent(disposition.split('filename=')[1]?.replace(/"/g, ''))
      : '进出记录.csv'
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
  } catch {
    // cancelled or error
  }
}

onMounted(() => fetchList())
</script>

<style scoped>
.records-page {
  /* wrapper */
}

.filter-bar {
  background: #fff;
  border-radius: 10px;
  padding: 16px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.filter-bar label {
  font-size: 13px;
  color: #64748B;
  white-space: nowrap;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  gap: 12px;
  flex-wrap: wrap;
}

.toolbar-right {
  display: flex;
  gap: 10px;
}

.table-card {
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.plate-num {
  font-weight: 600;
  color: #0F172A;
  letter-spacing: 1px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  padding: 12px 16px;
  border-top: 1px solid #F1F5F9;
}

.info-text {
  height: 36px;
  line-height: 36px;
  padding: 0 12px;
  background: #F8FAFC;
  border-radius: 6px;
  font-size: 13px;
  color: #64748B;
}

.exit-query {
  display: flex;
  gap: 10px;
  width: 100%;
}

.exit-info {
  margin-top: 16px;
  padding: 16px;
  background: #F8FAFC;
  border-radius: 8px;
}

.exit-empty {
  margin-top: 16px;
  padding: 16px;
  border: 1px dashed #CBD5E1;
  border-radius: 8px;
  color: #64748B;
  font-size: 13px;
  text-align: center;
}

.info-row {
  display: flex;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px solid #F1F5F9;
  font-size: 13px;
}

.info-row:last-child {
  border-bottom: none;
}

.info-label { color: #64748B; }
.info-value { color: #0F172A; font-weight: 500; }

@media (max-width: 767px) {
  .filter-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .toolbar-right {
    justify-content: flex-start;
  }

  .exit-query {
    flex-direction: column;
  }
}
</style>
