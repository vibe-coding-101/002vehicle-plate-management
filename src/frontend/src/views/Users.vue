<template>
  <div class="users-page">
    <!-- 操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <h3>用户管理</h3>
      </div>
      <el-button type="primary" @click="openCreateDialog">
        <el-icon><Plus /></el-icon>
        注册用户
      </el-button>
    </div>

    <!-- 用户列表 -->
    <div class="table-card">
      <el-table
        :data="tableData"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无用户数据"
      >
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="role" label="角色" min-width="100">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? '' : 'info'" size="small">
              {{ row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" min-width="100">
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 'active'"
              active-text="启用"
              inactive-text="禁用"
              :loading="statusSwitching[row.id]"
              @change="handleToggleStatus(row)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="创建时间" min-width="160">
          <template #default="{ row }">{{ formatLocalTime(row.createdAt) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openRoleDialog(row)">编辑角色</el-button>
            <el-button link type="warning" size="small" @click="openResetDialog(row)">重置密码</el-button>
            <el-button link type="success" size="small" @click="handleToggleStatus(row)">{{ row.status === 'inactive' ? '启用' : '禁用' }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 注册用户弹窗 -->
    <el-dialog v-model="createDialogVisible" title="注册用户" width="460px" destroy-on-close>
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="100px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="createForm.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="初始密码" prop="password">
          <el-input v-model="createForm.password" type="password" show-password placeholder="请输入初始密码（不少于6位）" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="createForm.role" placeholder="请选择角色" style="width: 100%;">
            <el-option label="管理员" value="admin" />
            <el-option label="普通用户" value="user" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="createSubmitting" @click="handleCreate">确认注册</el-button>
      </template>
    </el-dialog>

    <!-- 编辑角色弹窗 -->
    <el-dialog v-model="roleDialogVisible" title="编辑角色" width="460px" destroy-on-close>
      <el-form ref="roleFormRef" :model="roleForm" :rules="roleRules" label-width="100px">
        <el-form-item label="用户名">
          <el-input :model-value="roleForm.username" disabled />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="roleForm.role" placeholder="请选择角色" style="width: 100%;">
            <el-option label="管理员" value="admin" />
            <el-option label="普通用户" value="user" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="roleSubmitting" @click="handleUpdateRole">确认修改</el-button>
      </template>
    </el-dialog>

    <!-- 重置密码弹窗 -->
    <el-dialog v-model="resetDialogVisible" title="重置密码" width="460px" destroy-on-close>
      <el-form ref="resetFormRef" :model="resetForm" :rules="resetRules" label-width="100px">
        <el-form-item label="新密码" prop="newPassword">
          <el-input v-model="resetForm.newPassword" type="password" show-password placeholder="请输入新密码（不少于6位）" />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input v-model="resetForm.confirmPassword" type="password" show-password placeholder="请再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetSubmitting" @click="handleResetPassword">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'

function formatLocalTime(iso) {
  if (!iso) return '-'
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
import { Plus } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getUsersApi, createUserApi, updateUserRoleApi, resetUserPasswordApi, toggleUserStatusApi } from '../api/users'

const loading = ref(false)
const tableData = ref([])

// 注册用户
const createDialogVisible = ref(false)
const createSubmitting = ref(false)
const createFormRef = ref(null)
const createForm = reactive({
  username: '',
  password: '',
  role: 'user'
})

const createRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 6, message: '密码不少于6位', trigger: 'blur' }
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

// 编辑角色
const roleDialogVisible = ref(false)
const roleSubmitting = ref(false)
const roleFormRef = ref(null)
const editingUserId = ref(null)
const roleForm = reactive({
  username: '',
  role: ''
})

const roleRules = {
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

// 重置密码
const resetDialogVisible = ref(false)
const resetSubmitting = ref(false)
const resetFormRef = ref(null)
const resetUserId = ref(null)
const resetForm = reactive({
  newPassword: '',
  confirmPassword: ''
})

const validateResetConfirm = (rule, value, callback) => {
  if (value !== resetForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const resetRules = {
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码不少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateResetConfirm, trigger: 'blur' }
  ]
}

async function fetchList() {
  loading.value = true
  try {
    const res = await getUsersApi()
    tableData.value = res.data
  } catch { /* handled */ }
  loading.value = false
}

function openCreateDialog() {
  Object.assign(createForm, { username: '', password: '', role: 'user' })
  createDialogVisible.value = true
}

async function handleCreate() {
  const valid = await createFormRef.value?.validate().catch(() => false)
  if (!valid) return

  createSubmitting.value = true
  try {
    await createUserApi({
      username: createForm.username.trim(),
      password: createForm.password,
      role: createForm.role
    })
    ElMessage.success('用户注册成功')
    createDialogVisible.value = false
    fetchList()
  } catch { /* handled */ }
  createSubmitting.value = false
}

function openRoleDialog(row) {
  editingUserId.value = row.id
  Object.assign(roleForm, { username: row.username, role: row.role })
  roleDialogVisible.value = true
}

async function handleUpdateRole() {
  const valid = await roleFormRef.value?.validate().catch(() => false)
  if (!valid) return

  roleSubmitting.value = true
  try {
    await updateUserRoleApi(editingUserId.value, { role: roleForm.role })
    ElMessage.success('角色更新成功')
    roleDialogVisible.value = false
    fetchList()
  } catch { /* handled */ }
  roleSubmitting.value = false
}

function openResetDialog(row) {
  resetUserId.value = row.id
  Object.assign(resetForm, { newPassword: '', confirmPassword: '' })
  resetDialogVisible.value = true
}

async function handleResetPassword() {
  const valid = await resetFormRef.value?.validate().catch(() => false)
  if (!valid) return

  resetSubmitting.value = true
  try {
    await resetUserPasswordApi(resetUserId.value, {
      newPassword: resetForm.newPassword,
      confirmPassword: resetForm.confirmPassword
    })
    ElMessage.success('密码重置成功')
    resetDialogVisible.value = false
    fetchList()
  } catch { /* handled */ }
  resetSubmitting.value = false
}

const statusSwitching = ref({})

async function handleToggleStatus(row) {
  if (statusSwitching.value[row.id]) return
  statusSwitching.value[row.id] = true
  try {
    const newStatus = row.status === 'inactive' ? 'active' : 'inactive'
    await toggleUserStatusApi(row.id, { status: newStatus })
    ElMessage.success(newStatus === 'inactive' ? '用户已禁用' : '用户已启用')
  } catch { /* handled */ }
  statusSwitching.value[row.id] = false
  fetchList()
}

onMounted(() => fetchList())
</script>

<style scoped>
.users-page {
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

.toolbar-left h3 {
  font-size: 16px;
  font-weight: 600;
  color: #0F172A;
}

.table-card {
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

@media (max-width: 767px) {
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
