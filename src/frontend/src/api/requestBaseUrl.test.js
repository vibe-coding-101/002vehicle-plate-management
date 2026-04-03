import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

test('默认 baseURL 使用同源 /api/v1，避免 localhost 与 127.0.0.1 的跨域问题', () => {
  const requestSource = fs.readFileSync(path.join(__dirname, 'request.js'), 'utf8')

  assert.equal(
    requestSource.includes("baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1'"),
    true
  )
})
