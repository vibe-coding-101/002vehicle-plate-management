/**
 * 健康检查接口测试
 */
const request = require('supertest');
const { resetDatabase } = require('./setup');
const app = require('../index');

beforeAll(() => {
  resetDatabase();
});

describe('Health Check', () => {
  test('GET /api/v1/health - 无需登录即可返回服务状态', async () => {
    const res = await request(app)
      .get('/api/v1/health');

    expect(res.status).toBe(200);
    expect(res.body).toEqual({
      code: 200,
      message: 'success',
      data: {
        status: 'ok',
      },
    });
  });
});
