/**
 * 测试环境设置
 * - 设置环境变量（必须在 require app 之前）
 * - 使用内存数据库
 * - 提供数据库重置功能
 */

// 设置测试环境变量（必须在 require 任何模块之前）
process.env.JWT_SECRET = 'test-secret-key-for-jest-at-least-32-bytes-long';
process.env.JWT_EXPIRES_IN = '1h';
process.env.DB_PATH = ':memory:';
process.env.ADMIN_DEFAULT_PASSWORD = 'admin123';
process.env.NODE_ENV = 'test';
process.env.CORS_ORIGIN = 'http://localhost:5173';

const { getDb } = require('../db/init');
const { recordLoginSuccess } = require('../middleware/loginLimiter');

/**
 * 重置数据库：清空所有业务数据，重新插入默认管理员和设置
 */
function resetDatabase() {
  // 重置登录限流器
  recordLoginSuccess('admin');
  recordLoginSuccess('nonexist');

  const db = getDb();

  // 清空所有业务数据
  db.exec('DELETE FROM record');
  db.exec('DELETE FROM plate');
  db.exec('DELETE FROM admin');

  // 重置管理员（默认不再要求首次改密）
  const bcrypt = require('bcryptjs');
  const passwordHash = bcrypt.hashSync('admin123', 10);
  db.prepare(
    'INSERT INTO admin (username, password_hash, force_change_pwd) VALUES (?, ?, 0)'
  ).run('admin', passwordHash);

  // 重置设置为默认值
  const defaults = {
    total_spots: '100',
    monthly_rate: '200',
    temp_first_hour_rate: '5',
    temp_addon_hour_rate: '3',
    free_duration_minutes: '15',
  };
  const stmt = db.prepare("UPDATE setting SET value = ? WHERE key = ?");
  for (const [key, value] of Object.entries(defaults)) {
    stmt.run(value, key);
  }
}

module.exports = { resetDatabase, getDb };
