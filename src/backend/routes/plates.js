const express = require('express');
const { getDb } = require('../db/init');
const { authMiddleware, forceChangePasswordMiddleware } = require('../middleware/auth');

const router = express.Router();

// 车牌号正则：支持普通蓝牌（7位）和新能源绿牌（8位）
const PLATE_REGEX = /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁][A-Z][A-Z0-9]{5,6}$/;

function formatPlate(row) {
  return {
    id: row.id,
    plateNumber: row.plate_number,
    ownerName: row.owner_name,
    phone: row.phone,
    vehicleType: row.vehicle_type,
    monthlyStart: row.monthly_start,
    monthlyEnd: row.monthly_end,
    remark: row.remark,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

// GET /api/v1/plates/search - 搜索车牌（自动补全）
router.get('/search', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const { q, limit = 10 } = req.query;

    if (!q || q.trim().length === 0) {
      return res.status(400).json({ code: 400, message: '搜索关键词不能为空', data: null });
    }

    const db = getDb();
    const safeLimit = Math.min(Math.max(parseInt(limit, 10) || 10, 1), 20);
    const rows = db.prepare(
      'SELECT id, plate_number, owner_name, vehicle_type FROM plate WHERE plate_number LIKE ? ORDER BY plate_number LIMIT ?'
    ).all(`${q.trim()}%`, safeLimit);

    res.json({
      code: 200,
      message: 'success',
      data: rows.map(r => ({
        id: r.id,
        plateNumber: r.plate_number,
        ownerName: r.owner_name,
        vehicleType: r.vehicle_type,
      })),
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/plates - 获取车牌列表（分页+搜索）
router.get('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const {
      page = 1,
      pageSize = 20,
      keyword,
      vehicleType,
    } = req.query;

    const safePage = Math.max(parseInt(page, 10) || 1, 1);
    const allowedPageSizes = [10, 20, 50];
    const safePageSize = allowedPageSizes.includes(parseInt(pageSize, 10)) ? parseInt(pageSize, 10) : 20;
    const offset = (safePage - 1) * safePageSize;

    const db = getDb();
    let whereClause = 'WHERE 1=1';
    const params = [];

    if (keyword && keyword.trim()) {
      whereClause += ' AND (plate_number LIKE ? OR owner_name LIKE ?)';
      params.push(`%${keyword.trim()}%`, `%${keyword.trim()}%`);
    }

    if (vehicleType && ['monthly', 'temporary'].includes(vehicleType)) {
      whereClause += ' AND vehicle_type = ?';
      params.push(vehicleType);
    }

    const totalRow = db.prepare(`SELECT COUNT(*) as count FROM plate ${whereClause}`).get(...params);
    const total = totalRow.count;

    const rows = db.prepare(
      `SELECT * FROM plate ${whereClause} ORDER BY created_at DESC LIMIT ? OFFSET ?`
    ).all(...params, safePageSize, offset);

    res.json({
      code: 200,
      message: 'success',
      data: {
        list: rows.map(formatPlate),
        total,
        page: safePage,
        pageSize: safePageSize,
      },
    });
  } catch (err) {
    next(err);
  }
});

// GET /api/v1/plates/:id - 获取车牌详情
router.get('/:id', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const row = db.prepare('SELECT * FROM plate WHERE id = ?').get(req.params.id);

    if (!row) {
      return res.status(404).json({ code: 404, message: '车牌记录不存在', data: null });
    }

    res.json({
      code: 200,
      message: 'success',
      data: formatPlate(row),
    });
  } catch (err) {
    next(err);
  }
});

// POST /api/v1/plates - 新增车牌
router.post('/', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const {
      plateNumber,
      ownerName,
      phone,
      vehicleType,
      monthlyStart,
      monthlyEnd,
      remark,
    } = req.body;

    // 必填校验
    if (!plateNumber || !plateNumber.trim()) {
      return res.status(400).json({ code: 400, message: '车牌号不能为空', data: null });
    }
    if (!ownerName || !ownerName.trim()) {
      return res.status(400).json({ code: 400, message: '业主姓名不能为空', data: null });
    }
    if (!vehicleType || !['monthly', 'temporary'].includes(vehicleType)) {
      return res.status(400).json({ code: 400, message: '车辆类型必须为 monthly 或 temporary', data: null });
    }

    // 车牌号格式校验
    const trimmedPlate = plateNumber.trim().toUpperCase();
    if (!PLATE_REGEX.test(trimmedPlate)) {
      return res.status(400).json({ code: 400, message: '车牌号格式不正确', data: null });
    }

    // 月租车辆必须有有效期
    if (vehicleType === 'monthly') {
      if (!monthlyStart || !monthlyEnd) {
        return res.status(400).json({ code: 400, message: '月租车辆必须填写有效期', data: null });
      }
    }

    // 唯一性检查
    const db = getDb();
    const existing = db.prepare('SELECT id FROM plate WHERE plate_number = ?').get(trimmedPlate);
    if (existing) {
      return res.status(409).json({ code: 409, message: '车牌号已存在', data: null });
    }

    const result = db.prepare(
      `INSERT INTO plate (plate_number, owner_name, phone, vehicle_type, monthly_start, monthly_end, remark, updated_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))`
    ).run(
      trimmedPlate,
      ownerName.trim(),
      phone ? phone.trim() : null,
      vehicleType,
      vehicleType === 'monthly' ? monthlyStart : null,
      vehicleType === 'monthly' ? monthlyEnd : null,
      remark ? remark.trim() : null
    );

    const newRow = db.prepare('SELECT * FROM plate WHERE id = ?').get(result.lastInsertRowid);

    res.status(201).json({
      code: 201,
      message: '车牌登记成功',
      data: formatPlate(newRow),
    });
  } catch (err) {
    next(err);
  }
});

// PUT /api/v1/plates/:id - 编辑车牌
router.put('/:id', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const {
      plateNumber,
      ownerName,
      phone,
      vehicleType,
      monthlyStart,
      monthlyEnd,
      remark,
    } = req.body;

    // 必填校验
    if (!plateNumber || !plateNumber.trim()) {
      return res.status(400).json({ code: 400, message: '车牌号不能为空', data: null });
    }
    if (!ownerName || !ownerName.trim()) {
      return res.status(400).json({ code: 400, message: '业主姓名不能为空', data: null });
    }
    if (!vehicleType || !['monthly', 'temporary'].includes(vehicleType)) {
      return res.status(400).json({ code: 400, message: '车辆类型必须为 monthly 或 temporary', data: null });
    }

    const trimmedPlate = plateNumber.trim().toUpperCase();
    if (!PLATE_REGEX.test(trimmedPlate)) {
      return res.status(400).json({ code: 400, message: '车牌号格式不正确', data: null });
    }

    if (vehicleType === 'monthly' && (!monthlyStart || !monthlyEnd)) {
      return res.status(400).json({ code: 400, message: '月租车辆必须填写有效期', data: null });
    }

    const db = getDb();
    const existing = db.prepare('SELECT * FROM plate WHERE id = ?').get(req.params.id);
    if (!existing) {
      return res.status(404).json({ code: 404, message: '车牌记录不存在', data: null });
    }

    // 唯一性检查（排除自身）
    const duplicate = db.prepare('SELECT id FROM plate WHERE plate_number = ? AND id != ?').get(trimmedPlate, req.params.id);
    if (duplicate) {
      return res.status(409).json({ code: 409, message: '车牌号与其他记录冲突', data: null });
    }

    db.prepare(
      `UPDATE plate SET plate_number = ?, owner_name = ?, phone = ?, vehicle_type = ?,
       monthly_start = ?, monthly_end = ?, remark = ?, updated_at = datetime('now')
       WHERE id = ?`
    ).run(
      trimmedPlate,
      ownerName.trim(),
      phone ? phone.trim() : null,
      vehicleType,
      vehicleType === 'monthly' ? monthlyStart : null,
      vehicleType === 'monthly' ? monthlyEnd : null,
      remark ? remark.trim() : null,
      req.params.id
    );

    const updated = db.prepare('SELECT * FROM plate WHERE id = ?').get(req.params.id);

    res.json({
      code: 200,
      message: '车牌信息更新成功',
      data: formatPlate(updated),
    });
  } catch (err) {
    next(err);
  }
});

// DELETE /api/v1/plates/:id - 删除车牌
router.delete('/:id', authMiddleware, forceChangePasswordMiddleware, (req, res, next) => {
  try {
    const db = getDb();
    const existing = db.prepare('SELECT * FROM plate WHERE id = ?').get(req.params.id);
    if (!existing) {
      return res.status(404).json({ code: 404, message: '车牌记录不存在', data: null });
    }

    db.prepare('DELETE FROM plate WHERE id = ?').run(req.params.id);

    res.json({
      code: 200,
      message: '车牌删除成功',
      data: null,
    });
  } catch (err) {
    next(err);
  }
});

module.exports = router;
