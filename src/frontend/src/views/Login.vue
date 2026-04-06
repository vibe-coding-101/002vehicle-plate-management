<template>
  <div class="login-page">
    <div class="login-card">
      <div class="logo-area">
        <div class="logo-icon">
          <el-icon :size="28" color="#fff"><Van /></el-icon>
        </div>
        <h1>车牌管理系统</h1>
        <p>停车场智能管理平台</p>
      </div>

      <el-alert
        v-if="loginError"
        :title="loginError"
        type="error"
        show-icon
        :closable="false"
        style="margin-bottom: 20px;"
      />

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        @submit.prevent="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            placeholder="请输入用户名"
            size="large"
            :prefix-icon="User"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            size="large"
            :prefix-icon="Lock"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            style="width: 100%;"
            @click="handleLogin"
          >
            登 录
          </el-button>
        </el-form-item>
      </el-form>

      <div class="footer-text">车牌管理系统 v0.3.0</div>
    </div>

  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, Van } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { useAuth } from '../composables/useAuth'

const router = useRouter()
const { login } = useAuth()

const formRef = ref(null)
const loading = ref(false)
const loginError = ref('')
const form = reactive({
  username: '',
  password: ''
})
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function handleLogin() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  loginError.value = ''
  try {
    const data = await login(form.username, form.password)
    if (data.role === 'admin') {
      router.push('/dashboard')
    } else {
      router.push('/plates')
    }
    if (data.forceChangePassword) {
      ElMessageBox.confirm(
        '检测到您仍在使用初始密码，建议尽快前往「账号设置」修改密码以确保安全。',
        '安全提示',
        { confirmButtonText: '知道了', showCancelButton: false, type: 'warning' }
      )
    }
  } catch {
    loginError.value = '用户名或密码错误，请重新输入'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: linear-gradient(135deg, #1E3A5F 0%, #2563EB 50%, #3B82F6 100%);
}
.login-card {
  background: #fff;
  border-radius: 16px;
  padding: 48px 40px;
  width: 100%;
  max-width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}
.logo-area {
  text-align: center;
  margin-bottom: 36px;
}
.logo-icon {
  width: 56px;
  height: 56px;
  background: #2563EB;
  border-radius: 14px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
}
.logo-area h1 {
  font-size: 22px;
  font-weight: 700;
  color: #0F172A;
  margin-bottom: 4px;
}
.logo-area p {
  font-size: 14px;
  color: #64748B;
}
.footer-text {
  text-align: center;
  margin-top: 24px;
  font-size: 12px;
  color: #94A3B8;
}
@media (max-width: 480px) {
  .login-card {
    padding: 32px 24px;
    border-radius: 12px;
  }
}
</style>
