/**
 * 系统设置接口测试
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
});

describe('Settings Module', () => {
  describe('GET /api/v1/settings - 获取系统设置', () => {
    test('获取设置成功', async () => {
      const res = await request(app)
        .get('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.totalSpots).toBe(100);
      expect(res.body.data.monthlyRate).toBe(200);
      expect(res.body.data.tempFirstHourRate).toBe(5);
      expect(res.body.data.tempAddonHourRate).toBe(3);
      expect(res.body.data.freeDurationMinutes).toBe(15);
    });
  });

  describe('PUT /api/v1/settings - 更新系统设置', () => {
    test('更新车位总数成功', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ totalSpots: 200 });

      expect(res.status).toBe(200);
      expect(res.body.data.totalSpots).toBe(200);
      expect(res.body.message).toContain('设置已保存');
    });

    test('更新收费费率成功', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({
          tempFirstHourRate: 8,
          tempAddonHourRate: 5,
        });

      expect(res.status).toBe(200);
      expect(res.body.data.tempFirstHourRate).toBe(8);
      expect(res.body.data.tempAddonHourRate).toBe(5);
    });

    test('更新免费时长成功', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ freeDurationMinutes: 30 });

      expect(res.status).toBe(200);
      expect(res.body.data.freeDurationMinutes).toBe(30);
    });

    test('失败 - totalSpots 为负数', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ totalSpots: -1 });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('正整数');
    });

    test('失败 - totalSpots 为 0', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ totalSpots: 0 });

      expect(res.status).toBe(400);
    });

    test('失败 - monthlyRate 为负数', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ monthlyRate: -10 });

      expect(res.status).toBe(400);
    });

    test('失败 - freeDurationMinutes 为负数', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ freeDurationMinutes: -1 });

      expect(res.status).toBe(400);
    });

    test('失败 - 值为非数字类型', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ totalSpots: 'abc' });

      expect(res.status).toBe(400);
    });

    test('失败 - 未知的设置项', async () => {
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ unknownKey: 100 });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('未知');
    });

    test('部分更新不影响其他设置项', async () => {
      // 先恢复默认
      await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ totalSpots: 100 });

      // 只更新 tempFirstHourRate
      const res = await request(app)
        .put('/api/v1/settings')
        .set('Authorization', `Bearer ${token}`)
        .send({ tempFirstHourRate: 10 });

      expect(res.status).toBe(200);
      expect(res.body.data.tempFirstHourRate).toBe(10);
      expect(res.body.data.totalSpots).toBe(100); // 不受影响
    });
  });
});
