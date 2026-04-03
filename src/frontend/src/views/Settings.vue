<template>
  <div class="settings-page" v-loading="loading">
    <!-- 基础设置 -->
    <div class="setting-card">
      <div class="setting-card-header">
        <div class="card-icon blue">
          <el-icon :size="18"><Notebook /></el-icon>
        </div>
        <div>
          <h3>基础设置</h3>
          <p>配置停车场基本参数</p>
        </div>
      </div>
      <div class="setting-card-body">
        <div class="form-group">
          <label class="form-label">车位总数 <span class="required">*</span></label>
          <div class="input-suffix">
            <el-input-number v-model="basicForm.totalSpots" :min="1" :max="9999" :step="1" />
            <span class="suffix">个</span>
          </div>
          <div class="form-hint">修改后即时生效，影响车位占用率计算</div>
        </div>
        <div class="form-group">
          <label class="form-label">免费时长</label>
          <div class="input-suffix">
            <el-input-number v-model="basicForm.freeDurationMinutes" :min="0" :max="1440" :step="5" />
            <span class="suffix">分钟</span>
          </div>
          <div class="form-hint">停车不超过此时长免费放行，默认 15 分钟</div>
        </div>
      </div>
      <div class="setting-card-footer">
        <el-button type="primary" :loading="savingBasic" @click="saveBasic">保存设置</el-button>
      </div>
    </div>

    <!-- 收费标准 -->
    <div class="setting-card">
      <div class="setting-card-header">
        <div class="card-icon green">
          <el-icon :size="18"><Money /></el-icon>
        </div>
        <div>
          <h3>收费标准</h3>
          <p>设置月租和临时停车费用</p>
        </div>
      </div>
      <div class="setting-card-body">
        <div class="section-divider">月租收费标准</div>
        <div class="form-group">
          <label class="form-label">月租费用</label>
          <div class="input-suffix">
            <el-input-number v-model="feeForm.monthlyRate" :min="0" :step="10" />
            <span class="suffix">元/月</span>
          </div>
        </div>

        <div class="section-divider" style="margin-top: 28px">临时停车收费标准</div>
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">首小时费率</label>
            <div class="input-suffix">
              <el-input-number v-model="feeForm.tempFirstHourRate" :min="0" :step="1" />
              <span class="suffix">元</span>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">后续每小时费率</label>
            <div class="input-suffix">
              <el-input-number v-model="feeForm.tempAddonHourRate" :min="0" :step="1" />
              <span class="suffix">元/小时</span>
            </div>
          </div>
        </div>
        <div class="form-hint" style="margin-top: 12px">
          计费规则：首小时 <strong>{{ feeForm.tempFirstHourRate }} 元</strong>，
          之后每小时 <strong>{{ feeForm.tempAddonHourRate }} 元</strong>，
          不足一小时按一小时计算。免费时长内不收费。
        </div>
      </div>
      <div class="setting-card-footer">
        <el-button type="primary" :loading="savingFee" @click="saveFee">保存设置</el-button>
      </div>
    </div>

    <!-- 账号安全 -->
    <div class="setting-card">
      <div class="setting-card-header">
        <div class="card-icon amber">
          <el-icon :size="18"><Lock /></el-icon>
        </div>
        <div>
          <h3>账号安全</h3>
          <p>修改管理员登录密码</p>
        </div>
      </div>
      <div class="setting-card-body">
        <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="100px">
          <el-form-item label="当前密码" prop="currentPassword">
            <el-input v-model="pwdForm.currentPassword" type="password" show-password placeholder="请输入当前密码" />
          </el-form-item>
          <el-form-item label="新密码" prop="newPassword">
            <el-input v-model="pwdForm.newPassword" type="password" show-password placeholder="请输入新密码（不少于6位）" />
            <div class="form-hint">密码长度不少于 6 位，建议包含字母和数字</div>
          </el-form-item>
          <el-form-item label="确认新密码" prop="confirmPassword">
            <el-input v-model="pwdForm.confirmPassword" type="password" show-password placeholder="请再次输入新密码" />
          </el-form-item>
        </el-form>
      </div>
      <div class="setting-card-footer">
        <el-button type="primary" :loading="savingPwd" @click="changePassword">修改密码</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Notebook, Money, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getSettingsApi, updateSettingsApi } from '../api/settings'
import { useAuth } from '../composables/useAuth'

const { changePassword: changePasswordApi } = useAuth()

const loading = ref(false)
const savingBasic = ref(false)
const savingFee = ref(false)
const savingPwd = ref(false)

const basicForm = reactive({
  totalSpots: 100,
  freeDurationMinutes: 15
})

const feeForm = reactive({
  monthlyRate: 200,
  tempFirstHourRate: 5,
  tempAddonHourRate: 3
})

const pwdFormRef = ref(null)
const pwdForm = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const validateConfirm = (rule, value, callback) => {
  if (value !== pwdForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const pwdRules = {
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

async function fetchSettings() {
  loading.value = true
  try {
    const res = await getSettingsApi()
    const data = res.data
    basicForm.totalSpots = data.totalSpots
    basicForm.freeDurationMinutes = data.freeDurationMinutes
    feeForm.monthlyRate = data.monthlyRate
    feeForm.tempFirstHourRate = data.tempFirstHourRate
    feeForm.tempAddonHourRate = data.tempAddonHourRate
  } catch { /* handled */ }
  loading.value = false
}

async function saveBasic() {
  savingBasic.value = true
  try {
    await updateSettingsApi({
      totalSpots: basicForm.totalSpots,
      freeDurationMinutes: basicForm.freeDurationMinutes
    })
    ElMessage.success('设置已保存')
  } catch { /* handled */ }
  savingBasic.value = false
}

async function saveFee() {
  savingFee.value = true
  try {
    await updateSettingsApi({
      monthlyRate: feeForm.monthlyRate,
      tempFirstHourRate: feeForm.tempFirstHourRate,
      tempAddonHourRate: feeForm.tempAddonHourRate
    })
    ElMessage.success('设置已保存')
  } catch { /* handled */ }
  savingFee.value = false
}

async function changePassword() {
  const valid = await pwdFormRef.value?.validate().catch(() => false)
  if (!valid) return

  savingPwd.value = true
  try {
    await changePasswordApi(
      pwdForm.currentPassword,
      pwdForm.newPassword,
      pwdForm.confirmPassword
    )
    ElMessage.success('密码修改成功')
    pwdForm.currentPassword = ''
    pwdForm.newPassword = ''
    pwdForm.confirmPassword = ''
  } catch { /* handled */ }
  savingPwd.value = false
}

onMounted(() => fetchSettings())
</script>

<style scoped>
.settings-page {
  max-width: 760px;
}

.setting-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  margin-bottom: 20px;
  overflow: hidden;
}

.setting-card-header {
  padding: 20px 24px;
  border-bottom: 1px solid #F1F5F9;
  display: flex;
  align-items: center;
  gap: 12px;
}

.card-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.card-icon.blue { background: #EFF6FF; color: #2563EB; }
.card-icon.green { background: #D1FAE5; color: #059669; }
.card-icon.amber { background: #FEF3C7; color: #D97706; }

.setting-card-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: #0F172A;
}

.setting-card-header p {
  font-size: 12px;
  color: #64748B;
  margin-top: 2px;
}

.setting-card-body {
  padding: 24px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group:last-child {
  margin-bottom: 0;
}

.form-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: #334155;
  margin-bottom: 6px;
}

.required { color: #EF4444; }

.form-hint {
  font-size: 12px;
  color: #94A3B8;
  margin-top: 4px;
}

.input-suffix {
  display: flex;
  align-items: center;
  gap: 8px;
}

.suffix {
  font-size: 13px;
  color: #64748B;
  white-space: nowrap;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.section-divider {
  font-size: 13px;
  font-weight: 500;
  color: #64748B;
  padding-bottom: 12px;
  border-bottom: 1px solid #F1F5F9;
  margin-bottom: 20px;
}

.setting-card-footer {
  padding: 16px 24px;
  border-top: 1px solid #F1F5F9;
  display: flex;
  justify-content: flex-end;
}

@media (max-width: 767px) {
  .settings-page {
    max-width: 100%;
  }

  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
