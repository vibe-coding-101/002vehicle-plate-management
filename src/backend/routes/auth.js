const express = require('express');
const jwt = require('jsonwebtoken');
const bcrypt = require('bcryptjs');
const { getDb } = require('../db/init');
const { authMiddleware, forceChangePasswordMiddleware } = require('../middleware/auth');
const { checkLoginLimit, recordLoginFailure, recordLoginSuccess } = require('../middleware/loginLimiter');

const router = express.Router();

// POST /api/v1/auth/login - 管理员登录
router.post('/login', (req, res, next) => {
  try {
    const { username, password } = req.body;

    if (!username || !password) {
      return res.status(400).json({ code: 400, message: '用户名和密码不能为空', data: null });
    }

    // 检查登录限流
    checkLoginLimit(username);

    const db = getDb();
    const admin = db.prepare('SELECT * FROM admin WHERE username = ?').get(username);

    if (!admin) {
      recordLoginFailure(username);
      return res.status(401).json({ code: 401, message: '用户名或密码错误', data: null });
    }

    const isValid = bcrypt.compareSync(password, admin.password_hash);
    if (!isValid) {
      recordLoginFailure(username);
      return res.status(401).json({ code: 401, message: '用户名或密码错误', data: null });
    }

    recordLoginSuccess(username);

    const token = jwt.sign(
      { id: admin.id, username: admin.username },
      process.env.JWT_SECRET,
      { expiresIn: process.env.JWT_EXPIRES_IN || '24h' }
    );

    res.json({
      code: 200,
      message: 'success',
      data: {
        token,
        expiresIn: 86400,
      },
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/auth/me - 获取当前用户信息
router.get('/me', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const admin = db.prepare('SELECT id, username FROM admin WHERE id = ?').get(req.user.id);

    if (!admin) {
      return res.status(404).json({ code: 404, message: '用户不存在', data: null });
    }

    res.json({
      code: 200,
      message: 'success',
      data: {
        id: admin.id,
        username: admin.username,
      },
    });
  } catch (err) {
    next(err);
  }
});

// PUT /api/v1/auth/password - 修改密码
router.put('/password', authMiddleware, (req, res, next) => {
  try {
    const { currentPassword, newPassword, confirmPassword } = req.body;

    if (!currentPassword || !newPassword || !confirmPassword) {
      return res.status(400).json({ code: 400, message: '请填写完整密码信息', data: null });
    }

    if (newPassword.length < 6) {
      return res.status(400).json({ code: 400, message: '新密码不少于6位', data: null });
    }

    if (newPassword !== confirmPassword) {
      return res.status(400).json({ code: 400, message: '新密码与确认密码不一致', data: null });
    }

    const db = getDb();
    const admin = db.prepare('SELECT * FROM admin WHERE id = ?').get(req.user.id);

    if (!admin) {
      return res.status(404).json({ code: 404, message: '用户不存在', data: null });
    }

    const isValid = bcrypt.compareSync(currentPassword, admin.password_hash);
    if (!isValid) {
      return res.status(401).json({ code: 401, message: '当前密码错误', data: null });
    }

    const newPasswordHash = bcrypt.hashSync(newPassword, 10);
    db.prepare(
      "UPDATE admin SET password_hash = ?, force_change_pwd = 0, updated_at = datetime('now') WHERE id = ?"
    ).run(newPasswordHash, req.user.id);

    res.json({
      code: 200,
      message: '密码修改成功',
      data: null,
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
