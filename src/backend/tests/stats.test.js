/**
 * 统计看板接口测试
 */
const request = require('supertest');
const app = require('../index');
const { resetDatabase } = require('./setup');

let token;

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

  // 创建一些测试数据
  await request(app)
    .post('/api/v1/plates')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京P11111',
      ownerName: '统计月租',
      vehicleType: 'monthly',
      monthlyStart: '2026-04-01',
      monthlyEnd: '2026-04-30',
    });

  await request(app)
    .post('/api/v1/plates')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京P22222',
      ownerName: '统计临时',
      vehicleType: 'temporary',
    });

  // 登记进场
  await request(app)
    .post('/api/v1/records')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京P11111',
      entryTime: '2026-04-02T08:00:00.000Z',
    });

  await request(app)
    .post('/api/v1/records')
    .set('Authorization', `Bearer ${token}`)
    .send({
      plateNumber: '京P22222',
      entryTime: '2026-04-02T09:00:00.000Z',
    });

  // 让临时车辆出场
  const listRes = await request(app)
    .get('/api/v1/records?plateNumber=京P22222&status=in')
    .set('Authorization', `Bearer ${token}`);

  if (listRes.body.data.list.length > 0) {
    const recordId = listRes.body.data.list[0].id;
    await request(app)
      .put(`/api/v1/records/${recordId}/exit`)
      .set('Authorization', `Bearer ${token}`)
      .send({ exitTime: '2026-04-02T12:00:00.000Z' });
  }
});

describe('Stats Module', () => {
  describe('GET /api/v1/stats/parking-overview - 实时车位概览', () => {
    test('获取车位概览成功', async () => {
      const res = await request(app)
        .get('/api/v1/stats/parking-overview')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.totalSpots).toBe(100);
      expect(res.body.data.occupiedSpots).toBeGreaterThanOrEqual(0);
      expect(res.body.data.availableSpots).toBeGreaterThanOrEqual(0);
      expect(res.body.data.occupancyRate).toBeGreaterThanOrEqual(0);
      expect(res.body.data.monthlyIn).toBeGreaterThanOrEqual(0);
      expect(res.body.data.temporaryIn).toBeGreaterThanOrEqual(0);
      expect(res.body.data.lastUpdated).toBeDefined();
    });

    test('occupiedSpots + availableSpots = totalSpots', async () => {
      const res = await request(app)
        .get('/api/v1/stats/parking-overview')
        .set('Authorization', `Bearer ${token}`);

      const { totalSpots, occupiedSpots, availableSpots } = res.body.data;
      expect(occupiedSpots + availableSpots).toBe(totalSpots);
    });

    test('monthlyIn + temporaryIn = occupiedSpots', async () => {
      const res = await request(app)
        .get('/api/v1/stats/parking-overview')
        .set('Authorization', `Bearer ${token}`);

      const { occupiedSpots, monthlyIn, temporaryIn } = res.body.data;
      expect(monthlyIn + temporaryIn).toBe(occupiedSpots);
    });
  });

  describe('GET /api/v1/stats/peak-hours - 高峰时段分析', () => {
    test('获取高峰时段成功', async () => {
      const res = await request(app)
        .get('/api/v1/stats/peak-hours')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.days).toBe(7);
      expect(res.body.data.hours).toHaveLength(24);
      expect(res.body.data.topPeakHours).toBeInstanceOf(Array);
    });

    test('hours 数组包含 0-23 所有小时', async () => {
      const res = await request(app)
        .get('/api/v1/stats/peak-hours')
        .set('Authorization', `Bearer ${token}`);

      const hours = res.body.data.hours;
      for (let i = 0; i < 24; i++) {
        expect(hours[i].hour).toBe(i);
      }
    });

    test('days=30 参数', async () => {
      const res = await request(app)
        .get('/api/v1/stats/peak-hours?days=30')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.days).toBe(30);
    });

    test('无效 days 参数默认 7', async () => {
      const res = await request(app)
        .get('/api/v1/stats/peak-hours?days=99')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.days).toBe(7);
    });
  });

  describe('GET /api/v1/stats/revenue - 收入统计', () => {
    test('获取收入统计成功', async () => {
      const res = await request(app)
        .get('/api/v1/stats/revenue')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.currentMonth).toBeDefined();
      expect(res.body.data.currentMonth.month).toBeDefined();
      expect(res.body.data.currentMonth.temporaryIncome).toBeGreaterThanOrEqual(0);
      expect(res.body.data.currentMonth.monthlyIncome).toBeGreaterThanOrEqual(0);
      expect(res.body.data.currentMonth.totalIncome).toBeGreaterThanOrEqual(0);
      expect(res.body.data.monthlyTrend).toBeInstanceOf(Array);
    });

    test('monthlyTrend 包含 6 个月数据', async () => {
      const res = await request(app)
        .get('/api/v1/stats/revenue')
        .set('Authorization', `Bearer ${token}`);

      expect(res.body.data.monthlyTrend).toHaveLength(6);
    });

    test('totalIncome = temporaryIncome + monthlyIncome', async () => {
      const res = await request(app)
        .get('/api/v1/stats/revenue')
        .set('Authorization', `Bearer ${token}`);

      const { temporaryIncome, monthlyIncome, totalIncome } = res.body.data.currentMonth;
      expect(totalIncome).toBe(temporaryIncome + monthlyIncome);
    });
  });
});
