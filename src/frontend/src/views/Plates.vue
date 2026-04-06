<template>
  <div class="plates-page">
    <!-- 搜索区 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchForm.plateNumber"
          placeholder="车牌号"
          clearable
          style="width: 150px;"
          @input="handleSearch"
        />
        <el-input
          v-model="searchForm.ownerName"
          placeholder="业主姓名"
          clearable
          style="width: 140px;"
          @input="handleSearch"
        />
        <el-input
          v-model="searchForm.phone"
          placeholder="手机号"
          clearable
          style="width: 140px;"
          @input="handleSearch"
        />
        <el-input
          v-model="searchForm.parkingSpot"
          placeholder="车位号"
          clearable
          style="width: 120px;"
          @input="handleSearch"
        />
      </div>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>
        新增车牌
      </el-button>
      <el-button type="danger" :disabled="!selectedRows.length" @click="handleBatchDelete">
        <el-icon><Delete /></el-icon>
        批量删除 ({{ selectedRows.length }})
      </el-button>
    </div>

    <!-- 表格 -->
    <div class="table-card">
      <el-table
        ref="tableRef"
        :data="tableData"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无车牌数据，点击新增添加"
        :row-class-name="rowClassName"
        @sort-change="handleSortChange"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="45" />
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="plateNumber" label="车牌号" min-width="120">
          <template #default="{ row }">
            <span class="plate-num">{{ row.plateNumber }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="ownerName" label="业主姓名" min-width="100" />
        <el-table-column prop="phone" label="联系电话" min-width="130">
          <template #default="{ row }">{{ row.phone || '-' }}</template>
        </el-table-column>
        <el-table-column prop="parkingSpot" label="车位号" min-width="90" sortable="custom">
          <template #default="{ row }">{{ row.parkingSpot || '-' }}</template>
        </el-table-column>
        <el-table-column label="月租有效期" min-width="180" prop="monthlyEnd" sortable="custom">
          <template #default="{ row }">
            <span v-if="row.monthlyEnd" :class="{ 'expiry-warn': isExpiringSoon(row.monthlyEnd) }">
              {{ row.monthlyStart || '-' }} ~ {{ row.monthlyEnd }}
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">{{ row.remark || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑车牌' : '新增车牌'"
      width="520px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="车牌号" prop="plateNumber">
              <el-input v-model="form.plateNumber" placeholder="如：京A12345" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="业主姓名" prop="ownerName">
              <el-input v-model="form.ownerName" placeholder="请输入业主姓名" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系电话" prop="phone">
              <el-input v-model="form.phone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="车位号" prop="parkingSpot">
              <el-input v-model="form.parkingSpot" :placeholder="`1 ~ ${totalSpots}`" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="有效期（起）" prop="monthlyStart">
              <el-date-picker
                v-model="form.monthlyStart"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="有效期（止）" prop="monthlyEnd">
              <el-date-picker
                v-model="form.monthlyEnd"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="选填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确认保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Plus, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getPlatesApi, createPlateApi, updatePlateApi, deletePlateApi, batchDeletePlatesApi } from '../api/plates'
import { getSettingsApi } from '../api/settings'

const PLATE_REGEX = /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$/
const PHONE_REGEX = /^1[3-9]\d{9}$/

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const sortBy = ref('')
const sortOrder = ref('')
const totalSpots = ref(100)
const selectedRows = ref([])
const tableRef = ref(null)

const searchForm = reactive({
  plateNumber: '',
  ownerName: '',
  phone: '',
  parkingSpot: ''
})

const dialogVisible = ref(false)
const isEdit = ref(false)
const editingId = ref(null)
const formRef = ref(null)

const form = reactive({
  plateNumber: '',
  ownerName: '',
  phone: '',
  parkingSpot: '',
  monthlyStart: '',
  monthlyEnd: '',
  remark: ''
})

const validatePlate = (rule, value, callback) => {
  if (!value || !value.trim()) {
    callback(new Error('请输入车牌号'))
  } else if (!PLATE_REGEX.test(value.trim().toUpperCase())) {
    callback(new Error('请输入正确的车牌号格式（如：京A12345）'))
  } else {
    callback()
  }
}

const validatePhone = (rule, value, callback) => {
  if (!value || !value.trim()) {
    callback(new Error('请输入联系电话'))
  } else if (!PHONE_REGEX.test(value.trim())) {
    callback(new Error('请输入正确的手机号'))
  } else {
    callback()
  }
}

const validateParkingSpot = (rule, value, callback) => {
  if (!value || !value.trim()) {
    callback(new Error('请输入车位号'))
  } else {
    const num = Number(value)
    if (!Number.isInteger(num) || num < 1 || num > totalSpots.value) {
      callback(new Error(`车位号范围为 1 ~ ${totalSpots.value}`))
    } else {
      callback()
    }
  }
}

const rules = {
  plateNumber: [{ required: true, validator: validatePlate, trigger: 'blur' }],
  ownerName: [{ required: true, message: '请输入业主姓名', trigger: 'blur' }],
  phone: [{ required: true, validator: validatePhone, trigger: 'blur' }],
  parkingSpot: [{ required: true, validator: validateParkingSpot, trigger: 'blur' }],
  monthlyEnd: [{ required: true, message: '请选择有效期', trigger: 'change' }],
  monthlyStart: [{ required: true, message: '请选择有效期', trigger: 'change' }]
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    fetchList()
  }, 300)
}

function handleSortChange({ prop, order }) {
  sortBy.value = prop || ''
  sortOrder.value = order === 'ascending' ? 'asc' : order === 'descending' ? 'desc' : ''
  fetchList()
}

function isExpiringSoon(endDate) {
  if (!endDate) return false
  const end = new Date(endDate)
  const now = new Date()
  const diff = end.getTime() - now.getTime()
  const days = diff / (1000 * 60 * 60 * 24)
  return days <= 30
}

function rowClassName({ row }) {
  if (isExpiringSoon(row.monthlyEnd)) {
    return 'expiring-row'
  }
  return ''
}

async function fetchList() {
  loading.value = true
  try {
    const params = {}
    if (searchForm.plateNumber.trim()) params.plateNumber = searchForm.plateNumber.trim()
    if (searchForm.ownerName.trim()) params.ownerName = searchForm.ownerName.trim()
    if (searchForm.phone.trim()) params.phone = searchForm.phone.trim()
    if (searchForm.parkingSpot.trim()) params.parkingSpot = searchForm.parkingSpot.trim()
    if (sortBy.value) {
      params.sortBy = sortBy.value
      params.sortOrder = sortOrder.value
    }
    const res = await getPlatesApi(params)
    tableData.value = res.data.list
  } catch { /* handled */ }
  loading.value = false
}

function openDialog(row) {
  isEdit.value = !!row
  editingId.value = row?.id || null
  if (row) {
    Object.assign(form, {
      plateNumber: row.plateNumber,
      ownerName: row.ownerName,
      phone: row.phone || '',
      parkingSpot: row.parkingSpot || '',
      monthlyStart: row.monthlyStart || '',
      monthlyEnd: row.monthlyEnd || '',
      remark: row.remark || ''
    })
  } else {
    Object.assign(form, {
      plateNumber: '',
      ownerName: '',
      phone: '',
      parkingSpot: '',
      monthlyStart: new Date().toISOString().slice(0, 10),
      monthlyEnd: '',
      remark: ''
    })
  }
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const data = {
      plateNumber: form.plateNumber.trim().toUpperCase(),
      ownerName: form.ownerName.trim(),
      phone: form.phone?.trim() || undefined,
      parkingSpot: form.parkingSpot?.trim() || undefined,
      monthlyStart: form.monthlyStart || undefined,
      monthlyEnd: form.monthlyEnd || undefined,
      remark: form.remark?.trim() || undefined
    }

    if (isEdit.value) {
      await updatePlateApi(editingId.value, data)
      ElMessage.success('车牌信息更新成功')
    } else {
      await createPlateApi(data)
      ElMessage.success('车牌登记成功')
    }
    dialogVisible.value = false
    fetchList()
  } catch { /* handled */ }
  submitting.value = false
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `删除后车牌 ${row.plateNumber} 的所有信息将被清除，此操作不可恢复。`,
      '确认删除车牌？',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' }
    )
    await deletePlateApi(row.id)
    ElMessage.success('车牌删除成功')
    fetchList()
  } catch {
    // cancelled
  }
}

function handleSelectionChange(rows) {
  selectedRows.value = rows
}

async function handleBatchDelete() {
  if (!selectedRows.value.length) return
  try {
    await ElMessageBox.confirm(
      `确认删除选中的 ${selectedRows.value.length} 条车牌记录？此操作不可恢复。`,
      '批量删除确认',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' }
    )
    const ids = selectedRows.value.map(r => r.id)
    await batchDeletePlatesApi(ids)
    ElMessage.success(`成功删除 ${ids.length} 条车牌`)
    selectedRows.value = []
    fetchList()
  } catch {
    // cancelled or handled
  }
}

onMounted(() => {
  fetchList()
  getSettingsApi().then(res => {
    totalSpots.value = res.data?.totalSpots || 100
  }).catch(() => {})
})
</script>

<style scoped>
.plates-page {
  /* wrapper */
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  gap: 12px;
  flex-wrap: wrap;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  flex-wrap: wrap;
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

.expiry-warn {
  color: #EF4444;
  font-weight: 600;
}

@media (max-width: 767px) {
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .toolbar-left {
    flex-direction: column;
  }

  .toolbar-left .el-input {
    width: 100% !important;
  }
}
</style>

<style>
/* 到期高亮行样式需非 scoped */
.el-table .expiring-row {
  background-color: #FEF2F2 !important;
}
</style>
