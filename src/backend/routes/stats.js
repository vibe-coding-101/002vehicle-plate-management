const express = require('express');
const { getDb } = require('../db/init');
const { authMiddleware, forceChangePasswordMiddleware } = require('../middleware/auth');

const router = express.Router();

function getSettings(db) {
  const rows = db.prepare('SELECT key, value FROM setting').all();
  const settings = {};
  for (const row of rows) {
    settings[row.key] = parseFloat(row.value);
  }
  return settings;
}

// GET /api/v1/stats/parking-overview - 实时车位概览
router.get('/parking-overview', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const settings = getSettings(db);
    const totalSpots = settings.total_spots || 100;

    // 统计在场车辆数及按类型分组
    const inCount = db.prepare("SELECT COUNT(*) as count FROM record WHERE status = 'in'").get().count;
    const monthlyIn = db.prepare("SELECT COUNT(*) as count FROM record WHERE status = 'in' AND vehicle_type = 'monthly'").get().count;
    const temporaryIn = db.prepare("SELECT COUNT(*) as count FROM record WHERE status = 'in' AND vehicle_type != 'monthly'").get().count;

    const availableSpots = Math.max(totalSpots - inCount, 0);
    const occupancyRate = totalSpots > 0 ? parseFloat((inCount / totalSpots).toFixed(4)) : 0;

    res.json({
      code: 200,
      message: 'success',
      data: {
        totalSpots,
        occupiedSpots: inCount,
        availableSpots,
        occupancyRate,
        monthlyIn,
        temporaryIn,
        lastUpdated: new Date().toISOString(),
      },
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/stats/peak-hours - 高峰时段分析
router.get('/peak-hours', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    let { days = 7 } = req.query;
    days = [7, 30].includes(parseInt(days, 10)) ? parseInt(days, 10) : 7;

    const db = getDb();

    // 按小时统计进场量
    const rows = db.prepare(`
      SELECT CAST(strftime('%H', entry_time) AS INTEGER) as hour, COUNT(*) as count
      FROM record
      WHERE entry_time >= datetime('now', ?)
      GROUP BY hour
      ORDER BY hour
    `).all(`-${days} days`);

    // 构建 0-23 小时完整数据
    const hourMap = {};
    for (const r of rows) {
      hourMap[r.hour] = r.count;
    }

    // 实际统计天数（可能不足 days 天）
    const actualDays = Math.max(
      db.prepare(`
        SELECT COUNT(DISTINCT date(entry_time)) as days
        FROM record
        WHERE entry_time >= datetime('now', ?)
      `).get(`-${days} days`).days || 1,
      1
    );

    const hours = [];
    for (let h = 0; h < 24; h++) {
      hours.push({
        hour: h,
        avgCount: parseFloat(((hourMap[h] || 0) / actualDays).toFixed(1)),
      });
    }

    // 取 top 3 高峰时段
    const topPeakHours = [...hours]
      .sort((a, b) => b.avgCount - a.avgCount)
      .slice(0, 3);

    res.json({
      code: 200,
      message: 'success',
      data: {
        days,
        hours,
        topPeakHours,
      },
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/stats/revenue - 收入统计
router.get('/revenue', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();

    // 当月临时车辆收入
    const currentMonthTemp = db.prepare(`
      SELECT COALESCE(SUM(fee), 0) as total
      FROM record
      WHERE status = 'out'
        AND vehicle_type IN ('temporary', 'unregistered')
        AND strftime('%Y-%m', exit_time) = strftime('%Y-%m', 'now')
    `).get().total;

    // 当月月租车辆收入：按当月登记/续费且 vehicle_type=monthly 的车牌数量 * 月租费率
    const settings = getSettings(db);
    const monthlyRate = settings.monthly_rate || 200;

    const monthlyCount = db.prepare(`
      SELECT COUNT(*) as count FROM plate
      WHERE vehicle_type = 'monthly'
        AND monthly_start <= strftime('%Y-%m-%d', 'now', 'start of month', '+1 month', '-1 day')
        AND monthly_end >= strftime('%Y-%m-%d', 'now', 'start of month')
    `).get().count;

    const currentMonthMonthly = monthlyCount * monthlyRate;
    const currentMonthTotal = currentMonthTemp + currentMonthMonthly;
    const currentMonthStr = new Date().toISOString().slice(0, 7);

    // 近 6 个月趋势
    const monthlyTrend = [];
    for (let i = 5; i >= 0; i--) {
      const monthStr = new Date(new Date().getFullYear(), new Date().getMonth() - i, 1)
        .toISOString().slice(0, 7);

      const tempIncome = db.prepare(`
        SELECT COALESCE(SUM(fee), 0) as total
        FROM record
        WHERE status = 'out'
          AND vehicle_type IN ('temporary', 'unregistered')
          AND strftime('%Y-%m', exit_time) = ?
      `).get(monthStr).total;

      const mCount = db.prepare(`
        SELECT COUNT(*) as count FROM plate
        WHERE vehicle_type = 'monthly'
          AND monthly_start <= ? || '-' || CAST(('0' || (CAST(substr(?, 6, 2) AS INTEGER) * 1)) AS TEXT) || '-28'
          AND monthly_end >= ? || '-01'
      `).get(monthStr, monthStr, monthStr).count;

      monthlyTrend.push({
        month: monthStr,
        temporaryIncome: tempIncome,
        monthlyIncome: mCount * monthlyRate,
      });
    }

    res.json({
      code: 200,
      message: 'success',
      data: {
        currentMonth: {
          month: currentMonthStr,
          temporaryIncome: currentMonthTemp,
          monthlyIncome: currentMonthMonthly,
          totalIncome: currentMonthTotal,
        },
        monthlyTrend,
      },
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
