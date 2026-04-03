const express = require('express');
const { getDb } = require('../db/init');
const { authMiddleware, forceChangePasswordMiddleware } = require('../middleware/auth');

const router = express.Router();

// 设置项白名单
const SETTING_KEYS = [
  'total_spots',
  'monthly_rate',
  'temp_first_hour_rate',
  'temp_addon_hour_rate',
  'free_duration_minutes',
];

// camelCase -> snake_case 映射
const CAMEL_TO_SNAKE = {
  totalSpots: 'total_spots',
  monthlyRate: 'monthly_rate',
  tempFirstHourRate: 'temp_first_hour_rate',
  tempAddonHourRate: 'temp_addon_hour_rate',
  freeDurationMinutes: 'free_duration_minutes',
};

// snake_case -> camelCase 映射
const SNAKE_TO_CAMEL = {
  total_spots: 'totalSpots',
  monthly_rate: 'monthlyRate',
  temp_first_hour_rate: 'tempFirstHourRate',
  temp_addon_hour_rate: 'tempAddonHourRate',
  free_duration_minutes: 'freeDurationMinutes',
};

// GET /api/v1/settings - 获取系统设置
router.get('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const rows = db.prepare('SELECT key, value FROM setting').all();

    const data = {};
    for (const row of rows) {
      const camelKey = SNAKE_TO_CAMEL[row.key];
      if (camelKey) {
        data[camelKey] = parseFloat(row.value);
      }
    }

    res.json({
      code: 200,
      message: 'success',
      data,
    });
  } catch (err) {
    next(err);
  }
});

// PUT /api/v1/settings - 更新系统设置
router.put('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const updateData = req.body;

    // 参数校验
    for (const [camelKey, value] of Object.entries(updateData)) {
      const snakeKey = CAMEL_TO_SNAKE[camelKey];
      if (!snakeKey) {
        return res.status(400).json({ code: 400, message: `未知的设置项: ${camelKey}`, data: null });
      }

      if (typeof value !== 'number') {
        return res.status(400).json({ code: 400, message: `${camelKey} 必须为数字`, data: null });
      }

      if (camelKey === 'totalSpots' && (!Number.isInteger(value) || value < 1)) {
        return res.status(400).json({ code: 400, message: '车位总数必须为正整数', data: null });
      }
      if (camelKey === 'freeDurationMinutes' && (!Number.isInteger(value) || value < 0)) {
        return res.status(400).json({ code: 400, message: '免费时长必须为非负整数', data: null });
      }
      if (['monthlyRate', 'tempFirstHourRate', 'tempAddonHourRate'].includes(camelKey) && value < 0) {
        return res.status(400).json({ code: 400, message: `${camelKey} 不能为负数`, data: null });
      }
    }

    // 更新设置
    const updateStmt = db.prepare(
      "UPDATE setting SET value = ?, updated_at = datetime('now') WHERE key = ?"
    );

    for (const [camelKey, value] of Object.entries(updateData)) {
      const snakeKey = CAMEL_TO_SNAKE[camelKey];
      if (snakeKey) {
        updateStmt.run(String(value), snakeKey);
      }
    }

    // 返回更新后的完整设置
    const rows = db.prepare('SELECT key, value FROM setting').all();
    const data = {};
    for (const row of rows) {
      const camelKey = SNAKE_TO_CAMEL[row.key];
      if (camelKey) {
        data[camelKey] = parseFloat(row.value);
      }
    }

    res.json({
      code: 200,
      message: '设置已保存',
      data,
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
