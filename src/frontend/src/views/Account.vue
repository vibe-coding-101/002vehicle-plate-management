<template>
  <div class="account-page">
    <div class="account-card">
      <div class="card-header">
        <h3>账号设置</h3>
      </div>
      <div class="card-body">
        <!-- 用户信息 -->
        <div class="info-section">
          <div class="info-row">
            <span class="info-label">用户名</span>
            <span class="info-value">{{ username }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">角色</span>
            <el-tag :type="isAdmin ? '' : 'info'" size="small">{{ isAdmin ? '管理员' : '普通用户' }}</el-tag>
          </div>
        </div>

        <!-- 修改密码 -->
        <div class="divider"></div>
        <h4 class="section-title">修改密码</h4>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
          <el-form-item label="当前密码" prop="currentPassword">
            <el-input v-model="form.currentPassword" type="password" show-password placeholder="请输入当前密码" />
          </el-form-item>
          <el-form-item label="新密码" prop="newPassword">
            <el-input v-model="form.newPassword" type="password" show-password placeholder="请输入新密码（不少于6位）" />
          </el-form-item>
          <el-form-item label="确认新密码" prop="confirmPassword">
            <el-input v-model="form.confirmPassword" type="password" show-password placeholder="请再次输入新密码" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleSubmit">保存</el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useAuth } from '../composables/useAuth'

const { user, isAdmin, changePassword } = useAuth()

const username = computed(() => user.value?.username || '')
const saving = ref(false)
const formRef = ref(null)

const form = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const validateConfirm = (rule, value, callback) => {
  if (value !== form.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  currentPassword: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码不少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    await changePassword(form.currentPassword, form.newPassword, form.confirmPassword)
    ElMessage.success('密码修改成功')
    form.currentPassword = ''
    form.newPassword = ''
    form.confirmPassword = ''
  } catch { /* handled */ }
  saving.value = false
}
</script>

<style scoped>
.account-page {
  max-width: 600px;
}

.account-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.card-header {
  padding: 20px 24px;
  border-bottom: 1px solid #F1F5F9;
}

.card-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: #0F172A;
}

.card-body {
  padding: 24px;
}

.info-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 16px;
}

.info-label {
  font-size: 13px;
  font-weight: 500;
  color: #64748B;
  width: 80px;
  flex-shrink: 0;
}

.info-value {
  font-size: 14px;
  color: #0F172A;
}

.divider {
  height: 1px;
  background: #F1F5F9;
  margin: 24px 0;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #0F172A;
  margin-bottom: 20px;
}
</style>
