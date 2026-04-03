// 登录限流：同一用户名连续失败 5 次后锁定 15 分钟
const loginAttempts = new Map();

function checkLoginLimit(username) {
  const record = loginAttempts.get(username);
  if (record && record.lockUntil && Date.now() < record.lockUntil) {
    const remainMinutes = Math.ceil((record.lockUntil - Date.now()) / 60000);
    const error = new Error(`账户已锁定，请 ${remainMinutes} 分钟后重试`);
    error.statusCode = 429;
    throw error;
  }
}

function recordLoginFailure(username) {
  const record = loginAttempts.get(username) || { count: 0 };
  record.count += 1;
  if (record.count >= 5) {
    record.lockUntil = Date.now() + 15 * 60 * 1000;
    record.count = 0;
  }
  loginAttempts.set(username, record);
}

function recordLoginSuccess(username) {
  loginAttempts.delete(username);
}

module.exports = { checkLoginLimit, recordLoginFailure, recordLoginSuccess };
