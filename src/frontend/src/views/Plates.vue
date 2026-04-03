<template>
  <div class="plates-page">
    <!-- 操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="keyword"
          placeholder="搜索车牌号或业主姓名..."
          :prefix-icon="Search"
          clearable
          style="max-width: 320px;"
          @input="handleSearch"
        />
      </div>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>
        新增车牌
      </el-button>
    </div>

    <!-- 表格 -->
    <div class="table-card">
      <el-table
        :data="tableData"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无车牌数据，点击新增添加"
      >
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
        <el-table-column prop="vehicleType" label="车辆类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.vehicleType === 'monthly' ? '' : 'warning'" round size="small">
              {{ row.vehicleType === 'monthly' ? '月租' : '临时' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="月租有效期" min-width="180">
          <template #default="{ row }">
            <template v-if="row.vehicleType === 'monthly' && row.monthlyStart">
              {{ row.monthlyStart }} ~ {{ row.monthlyEnd }}
            </template>
            <template v-else>-</template>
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
            <el-form-item label="车辆类型" prop="vehicleType">
              <el-radio-group v-model="form.vehicleType">
                <el-radio value="monthly">月租</el-radio>
                <el-radio value="temporary">临时</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row v-if="form.vehicleType === 'monthly'" :gutter="16">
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
import { Search, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getPlatesApi, createPlateApi, updatePlateApi, deletePlateApi } from '../api/plates'

const PLATE_REGEX = /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$/

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')

const dialogVisible = ref(false)
const isEdit = ref(false)
const editingId = ref(null)
const formRef = ref(null)

const form = reactive({
  plateNumber: '',
  ownerName: '',
  phone: '',
  vehicleType: 'monthly',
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

const validateMonthlyStart = (rule, value, callback) => {
  if (form.vehicleType === 'monthly' && !value) {
    callback(new Error('月租车辆请选择有效期'))
  } else {
    callback()
  }
}

const rules = {
  plateNumber: [{ required: true, validator: validatePlate, trigger: 'blur' }],
  ownerName: [{ required: true, message: '请输入业主姓名', trigger: 'blur' }],
  vehicleType: [{ required: true, message: '请选择车辆类型', trigger: 'change' }],
  monthlyStart: [{ validator: validateMonthlyStart, trigger: 'change' }],
  monthlyEnd: [{ validator: validateMonthlyStart, trigger: 'change' }]
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    fetchList()
  }, 300)
}

async function fetchList() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      pageSize: pageSize.value
    }
    if (keyword.value.trim()) {
      params.keyword = keyword.value.trim()
    }
    const res = await getPlatesApi(params)
    tableData.value = res.data.list
    total.value = res.data.total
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
      vehicleType: row.vehicleType,
      monthlyStart: row.monthlyStart || '',
      monthlyEnd: row.monthlyEnd || '',
      remark: row.remark || ''
    })
  } else {
    Object.assign(form, {
      plateNumber: '',
      ownerName: '',
      phone: '',
      vehicleType: 'monthly',
      monthlyStart: '',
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
      vehicleType: form.vehicleType,
      monthlyStart: form.vehicleType === 'monthly' ? form.monthlyStart : undefined,
      monthlyEnd: form.vehicleType === 'monthly' ? form.monthlyEnd : undefined,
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

onMounted(() => fetchList())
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

@media (max-width: 767px) {
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .toolbar-left {
    flex-direction: column;
  }
}
</style>
