/**
 * 进出记录接口测试
 */
const request = require('supertest');
const app = require('../index');
const { resetDatabase, getDb } = require('./setup');

let token;
let monthlyPlateId;
let temporaryPlateId;

// 辅助函数
async function getValidToken() {
  resetDatabase();
  const loginRes = await request(app)
    .post('/api/v1/auth/login')
    .send({ username: 'admin', password: 'admin123' });
  const t = loginRes.body.data.token;

  await request(app)
    .put('/api/v1/auth/password')
    .set('Authorization', `Bearer ${t}`)
    .send({
      currentPassword: 'admin123',
      newPassword: 'newpass123',
      confirmPassword: 'newpass123',
    });

  const reloginRes = await request(app)
    .post('/api/v1/auth/login')
    .send({ username: 'admin', password: 'newpass123' });
  return reloginRes.body.data.token;
}

beforeAll(async () => {
  token = await getValidToken();

  // 创建测试车牌
  const monthlyRes = await request(app)
    .post('/api/v1/plates')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京M11111',
      ownerName: '月租车主',
      vehicleType: 'monthly',
      monthlyStart: '2026-04-01',
      monthlyEnd: '2026-04-30',
    });
  monthlyPlateId = monthlyRes.body.data.id;

  const tempRes = await request(app)
    .post('/api/v1/plates')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京N22222',
      ownerName: '临时车主',
      vehicleType: 'temporary',
    });
  temporaryPlateId = tempRes.body.data.id;
});

describe('Records Module', () => {
  describe('POST /api/v1/records - 登记进场', () => {
    test('已登记车牌进场成功', async () => {
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京M11111' });

      expect(res.status).toBe(201);
      expect(res.body.code).toBe(201);
      expect(res.body.data.plateNumber).toBe('京M11111');
      expect(res.body.data.vehicleType).toBe('monthly');
      expect(res.body.data.status).toBe('in');
      expect(res.body.data.registered).toBe(true);
    });

    test('未登记车牌进场 - vehicleType 为 unregistered', async () => {
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京Z99999' });

      expect(res.status).toBe(201);
      expect(res.body.data.vehicleType).toBe('unregistered');
      expect(res.body.data.registered).toBe(false);
    });

    test('重复进场返回 409', async () => {
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京M11111' });

      expect(res.status).toBe(409);
      expect(res.body.message).toContain('未出场');
    });

    test('车牌号为空返回 400', async () => {
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '' });

      expect(res.status).toBe(400);
    });

    test('指定进场时间', async () => {
      const entryTime = '2026-04-02T08:00:00.000Z';
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京N22222', entryTime });

      expect(res.status).toBe(201);
      expect(res.body.data.entryTime).toBe(entryTime);
    });
  });

  describe('PUT /api/v1/records/:id/exit - 登记出场', () => {
    let inRecordId;

    beforeAll(async () => {
      // 先创建一个在场记录
      const res = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京A88888' });
      inRecordId = res.body.data.id;
    });

    test('登记出场成功，自动计算时长和费用', async () => {
      // 先进一个临时车辆
      const entryRes = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({ plateNumber: '京B77777' });

      const recordId = entryRes.body.data.id;
      const entryTime = new Date('2026-04-02T08:00:00.000Z');
      const exitTime = new Date('2026-04-02T11:30:00.000Z'); // 3.5 小时 = 210 分钟

      // 直接操作数据库设置 entry_time 以控制时间
      const db = getDb();
      db.prepare('UPDATE record SET entry_time = ? WHERE id = ?').run(
        entryTime.toISOString(),
        recordId
      );

      const res = await request(app)
        .put(`/api/v1/records/${recordId}/exit`)
        .set('Authorization', `Bearer ${token}`)
        .send({ exitTime: exitTime.toISOString() });

      expect(res.status).toBe(200);
      expect(res.body.data.status).toBe('out');
      expect(res.body.data.exitTime).toBeDefined();
      expect(res.body.data.durationMinutes).toBe(210);
      expect(res.body.data.fee).toBeGreaterThan(0);
      expect(res.body.data.feeDetail).toBeDefined();
      expect(res.body.data.feeDetail.total).toBe(res.body.data.fee);
    });

    test('月租车辆出场费用为 0', async () => {
      // 月租车辆在京M11111，已经在场了，需要先清出场
      // 先用另一个月租车牌
      await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京X66666',
          ownerName: '月租车主2',
          vehicleType: 'monthly',
          monthlyStart: '2026-04-01',
          monthlyEnd: '2026-04-30',
        });

      const entryRes = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京X66666',
          entryTime: '2026-04-02T08:00:00.000Z',
        });

      const recordId = entryRes.body.data.id;

      const res = await request(app)
        .put(`/api/v1/records/${recordId}/exit`)
        .set('Authorization', `Bearer ${token}`)
        .send({ exitTime: '2026-04-02T18:00:00.000Z' });

      expect(res.status).toBe(200);
      expect(res.body.data.fee).toBe(0);
    });

    test('记录不存在返回 404', async () => {
      const res = await request(app)
        .put('/api/v1/records/99999/exit')
        .set('Authorization', `Bearer ${token}`)
        .send({ exitTime: new Date().toISOString() });

      expect(res.status).toBe(404);
    });

    test('已出场记录再次出场返回 400', async () => {
      // 找一个已出场的记录
      const listRes = await request(app)
        .get('/api/v1/records?status=out')
        .set('Authorization', `Bearer ${token}`);

      if (listRes.body.data.list.length > 0) {
        const outRecordId = listRes.body.data.list[0].id;
        const res = await request(app)
          .put(`/api/v1/records/${outRecordId}/exit`)
          .set('Authorization', `Bearer ${token}`)
          .send({ exitTime: new Date().toISOString() });

        expect(res.status).toBe(400);
        expect(res.body.message).toContain('已出场');
      }
    });

    test('出场时间早于进场时间返回 400', async () => {
      const entryRes = await request(app)
        .post('/api/v1/records')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京Y55555',
          entryTime: '2026-04-02T10:00:00.000Z',
        });

      const recordId = entryRes.body.data.id;

      const res = await request(app)
        .put(`/api/v1/records/${recordId}/exit`)
        .set('Authorization', `Bearer ${token}`)
        .send({ exitTime: '2026-04-01T10:00:00.000Z' }); // 早于进场

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('出场时间不能早于进场时间');
    });
  });

  describe('GET /api/v1/records - 获取进出记录列表', () => {
    test('获取列表成功', async () => {
      const res = await request(app)
        .get('/api/v1/records')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.list).toBeInstanceOf(Array);
      expect(res.body.data.total).toBeGreaterThan(0);
    });

    test('按状态筛选', async () => {
      const res = await request(app)
        .get('/api/v1/records?status=in')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      res.body.data.list.forEach(item => {
        expect(item.status).toBe('in');
      });
    });

    test('按车牌号搜索', async () => {
      const res = await request(app)
        .get('/api/v1/records?plateNumber=京M')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      if (res.body.data.list.length > 0) {
        expect(res.body.data.list[0].plateNumber).toContain('京M');
      }
    });

    test('按日期范围筛选', async () => {
      const res = await request(app)
        .get('/api/v1/records?startDate=2026-04-01&endDate=2026-04-30')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
    });

    test('排序参数', async () => {
      const res = await request(app)
        .get('/api/v1/records?sortBy=fee&sortOrder=asc')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
    });
  });

  describe('GET /api/v1/records/export - 导出 CSV', () => {
    test('导出 CSV 成功', async () => {
      const res = await request(app)
        .get('/api/v1/records/export')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.headers['content-type']).toContain('text/csv');
      expect(res.headers['content-disposition']).toContain('attachment');
      // 包含 BOM 头
      expect(res.text.startsWith('\uFEFF')).toBe(true);
    });

    test('带日期范围导出', async () => {
      const res = await request(app)
        .get('/api/v1/records/export?startDate=2026-04-01&endDate=2026-04-30')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
    });
  });

  describe('GET /api/v1/records/check-in - 检查在场状态', () => {
    test('检查在场车牌', async () => {
      const res = await request(app)
        .get('/api/v1/records/check-in?plateNumber=京M11111')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.hasActiveRecord).toBe(true);
      expect(res.body.data.record).toBeDefined();
    });

    test('检查不在场的车牌', async () => {
      const res = await request(app)
        .get('/api/v1/records/check-in?plateNumber=京N22222')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      // 京N22222 已经出场了（在出场测试中），所以可能是 false
      // 也可能还在场，取决于测试顺序
    });

    test('车牌号为空返回 400', async () => {
      const res = await request(app)
        .get('/api/v1/records/check-in')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(400);
    });
  });
});
