const express = require('express');
const { getDb } = require('../db/init');
const { authMiddleware, forceChangePasswordMiddleware } = require('../middleware/auth');
const { calculateFee } = require('../utils/fee');

const router = express.Router();

function getSettings(db) {
  const rows = db.prepare('SELECT key, value FROM setting').all();
  const settings = {};
  for (const row of rows) {
    settings[row.key] = parseFloat(row.value);
  }
  return settings;
}

function formatRecord(row) {
  return {
    id: row.id,
    plateId: row.plate_id,
    plateNumber: row.plate_number,
    vehicleType: row.vehicle_type,
    entryTime: row.entry_time,
    exitTime: row.exit_time,
    durationMinutes: row.duration_minutes,
    fee: row.fee,
    status: row.status,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

// GET /api/v1/records/export - 导出进出记录为 CSV
router.get('/export', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const {
      plateNumber,
      vehicleType,
      status,
      startDate,
      endDate,
    } = req.query;

    // 日期范围校验
    if (startDate && endDate) {
      const start = new Date(startDate);
      const end = new Date(endDate);
      const diffDays = (end - start) / (1000 * 60 * 60 * 24);
      if (diffDays > 365) {
        return res.status(400).json({ code: 400, message: '导出日期范围不能超过365天', data: null });
      }
    }

    const db = getDb();
    let whereClause = 'WHERE 1=1';
    const params = [];

    if (plateNumber && plateNumber.trim()) {
      whereClause += ' AND plate_number LIKE ?';
      params.push(`%${plateNumber.trim()}%`);
    }
    if (vehicleType && ['monthly', 'temporary', 'unregistered'].includes(vehicleType)) {
      whereClause += ' AND vehicle_type = ?';
      params.push(vehicleType);
    }
    if (status && ['in', 'out'].includes(status)) {
      whereClause += ' AND status = ?';
      params.push(status);
    }
    if (startDate) {
      whereClause += ' AND entry_time >= ?';
      params.push(startDate + 'T00:00:00.000Z');
    }
    if (endDate) {
      whereClause += ' AND entry_time <= ?';
      params.push(endDate + 'T23:59:59.999Z');
    }

    const rows = db.prepare(
      `SELECT * FROM record ${whereClause} ORDER BY entry_time DESC`
    ).all(...params);

    // 生成 CSV
    const vehicleTypeMap = { monthly: '月租', temporary: '临时', unregistered: '未登记' };
    const statusMap = { in: '在场', out: '已离场' };

    const csvLines = [
      '\uFEFF序号,车牌号,车辆类型,进场时间,出场时间,停留时长(分钟),应收金额(元),状态',
    ];

    rows.forEach((row, index) => {
      csvLines.push([
        index + 1,
        row.plate_number,
        vehicleTypeMap[row.vehicle_type] || row.vehicle_type,
        row.entry_time || '',
        row.exit_time || '',
        row.duration_minutes != null ? row.duration_minutes : '',
        row.fee != null ? row.fee : 0,
        statusMap[row.status] || row.status,
      ].join(','));
    });

    const startStr = startDate ? startDate.replace(/-/g, '') : 'all';
    const endStr = endDate ? endDate.replace(/-/g, '') : 'all';
    const filename = `进出记录_${startStr}_${endStr}.csv`;

    res.setHeader('Content-Type', 'text/csv; charset=utf-8');
    res.setHeader('Content-Disposition', `attachment; filename="${encodeURIComponent(filename)}"`);
    res.send(csvLines.join('\n'));
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/records/check-in - 检查车牌在场状态
router.get('/check-in', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const { plateNumber } = req.query;
    if (!plateNumber || !plateNumber.trim()) {
      return res.status(400).json({ code: 400, message: '车牌号不能为空', data: null });
    }

    const db = getDb();
    const activeRecord = db.prepare(
      "SELECT id, plate_number, entry_time FROM record WHERE plate_number = ? AND status = 'in' ORDER BY entry_time DESC LIMIT 1"
    ).get(plateNumber.trim().toUpperCase());

    res.json({
      code: 200,
      message: 'success',
      data: {
        hasActiveRecord: !!activeRecord,
        record: activeRecord ? {
          id: activeRecord.id,
          plateNumber: activeRecord.plate_number,
          entryTime: activeRecord.entry_time,
        } : null,
      },
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/records - 获取进出记录列表
router.get('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const {
      page = 1,
      pageSize = 20,
      plateNumber,
      vehicleType,
      status,
      startDate,
      endDate,
      sortBy = 'entry_time',
      sortOrder = 'desc',
    } = req.query;

    const safePage = Math.max(parseInt(page, 10) || 1, 1);
    const allowedPageSizes = [10, 20, 50];
    const safePageSize = allowedPageSizes.includes(parseInt(pageSize, 10)) ? parseInt(pageSize, 10) : 20;
    const offset = (safePage - 1) * safePageSize;

    // 排序字段白名单
    const allowedSortFields = ['entry_time', 'exit_time', 'fee', 'created_at'];
    const safeSortBy = allowedSortFields.includes(sortBy) ? sortBy : 'entry_time';
    const safeSortOrder = sortOrder.toLowerCase() === 'asc' ? 'ASC' : 'DESC';

    const db = getDb();
    let whereClause = 'WHERE 1=1';
    const params = [];

    if (plateNumber && plateNumber.trim()) {
      whereClause += ' AND plate_number LIKE ?';
      params.push(`%${plateNumber.trim()}%`);
    }
    if (vehicleType && ['monthly', 'temporary', 'unregistered'].includes(vehicleType)) {
      whereClause += ' AND vehicle_type = ?';
      params.push(vehicleType);
    }
    if (status && ['in', 'out'].includes(status)) {
      whereClause += ' AND status = ?';
      params.push(status);
    }
    if (startDate) {
      whereClause += ' AND entry_time >= ?';
      params.push(startDate + 'T00:00:00.000Z');
    }
    if (endDate) {
      whereClause += ' AND entry_time <= ?';
      params.push(endDate + 'T23:59:59.999Z');
    }

    const totalRow = db.prepare(`SELECT COUNT(*) as count FROM record ${whereClause}`).get(...params);
    const total = totalRow.count;

    const rows = db.prepare(
      `SELECT * FROM record ${whereClause} ORDER BY ${safeSortBy} ${safeSortOrder} LIMIT ? OFFSET ?`
    ).all(...params, safePageSize, offset);

    res.json({
      code: 200,
      message: 'success',
      data: {
        list: rows.map(formatRecord),
        total,
        page: safePage,
        pageSize: safePageSize,
      },
    });
  } catch (err) {
    next(err);
  }
});

// POST /api/v1/records - 登记进场
router.post('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const { plateNumber, entryTime } = req.body;

    if (!plateNumber || !plateNumber.trim()) {
      return res.status(400).json({ code: 400, message: '车牌号不能为空', data: null });
    }

    const trimmedPlate = plateNumber.trim().toUpperCase();
    const db = getDb();

    // 检查是否已有未出场记录
    const activeRecord = db.prepare(
      "SELECT id, plate_number, entry_time FROM record WHERE plate_number = ? AND status = 'in' LIMIT 1"
    ).get(trimmedPlate);

    if (activeRecord) {
      return res.status(409).json({
        code: 409,
        message: '该车牌存在未出场记录',
        data: {
          existingRecord: {
            id: activeRecord.id,
            plateNumber: activeRecord.plate_number,
            entryTime: activeRecord.entry_time,
          },
        },
      });
    }

    // 查询车牌信息
    const plate = db.prepare('SELECT id, vehicle_type FROM plate WHERE plate_number = ?').get(trimmedPlate);

    const plateId = plate ? plate.id : null;
    const vehicleType = plate ? plate.vehicle_type : 'unregistered';
    const now = entryTime || new Date().toISOString();

    const result = db.prepare(
      `INSERT INTO record (plate_id, plate_number, vehicle_type, entry_time, status, fee, updated_at)
       VALUES (?, ?, ?, ?, 'in', 0, datetime('now'))`
    ).run(plateId, trimmedPlate, vehicleType, now);

    const newRecord = db.prepare('SELECT * FROM record WHERE id = ?').get(result.lastInsertRowid);

    res.status(201).json({
      code: 201,
      message: '进场登记成功',
      data: {
        ...formatRecord(newRecord),
        registered: !!plate,
      },
    });
  } catch (err) {
    next(err);
  }
});

// PUT /api/v1/records/:id/exit - 登记出场
router.put('/:id/exit', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const { exitTime } = req.body;
    const db = getDb();

    const record = db.prepare('SELECT * FROM record WHERE id = ?').get(req.params.id);
    if (!record) {
      return res.status(404).json({ code: 404, message: '记录不存在', data: null });
    }

    if (record.status === 'out') {
      return res.status(400).json({ code: 400, message: '该记录已出场', data: null });
    }

    const exitTimeValue = exitTime || new Date().toISOString();

    // 校验出场时间不能早于进场时间
    if (new Date(exitTimeValue) < new Date(record.entry_time)) {
      return res.status(400).json({ code: 400, message: '出场时间不能早于进场时间', data: null });
    }

    // 计算停留时长
    const durationMs = new Date(exitTimeValue) - new Date(record.entry_time);
    const durationMinutes = Math.round(durationMs / 60000);

    // 计算费用
    const settings = getSettings(db);
    const { fee, feeDetail } = calculateFee(durationMinutes, record.vehicle_type, {
      freeDurationMinutes: settings.free_duration_minutes,
      tempFirstHourRate: settings.temp_first_hour_rate,
      tempAddonHourRate: settings.temp_addon_hour_rate,
    });

    db.prepare(
      `UPDATE record SET exit_time = ?, duration_minutes = ?, fee = ?, status = 'out', updated_at = datetime('now') WHERE id = ?`
    ).run(exitTimeValue, durationMinutes, fee, req.params.id);

    const updated = db.prepare('SELECT * FROM record WHERE id = ?').get(req.params.id);

    res.json({
      code: 200,
      message: '出场登记成功',
      data: {
        ...formatRecord(updated),
        feeDetail,
      },
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
