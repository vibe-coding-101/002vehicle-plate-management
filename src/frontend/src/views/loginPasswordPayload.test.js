import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

test('登录页不再在登录成功后打开首次改密弹窗', () => {
  const loginViewSource = fs.readFileSync(path.join(__dirname, 'Login.vue'), 'utf8')

  assert.equal(
    loginViewSource.includes('showChangePwd.value = true'),
    false
  )
})

test('登录页不再显示演示账号提示', () => {
  const loginViewSource = fs.readFileSync(path.join(__dirname, 'Login.vue'), 'utf8')

  assert.equal(
    loginViewSource.includes('演示账号：<strong>admin</strong> / <strong>admin123</strong>'),
    false
  )
})

test('鉴权逻辑不再维护首次改密状态', () => {
  const authSource = fs.readFileSync(path.join(__dirname, '../composables/useAuth.js'), 'utf8')

  assert.equal(
    authSource.includes('forceChangePassword'),
    false
  )
})
