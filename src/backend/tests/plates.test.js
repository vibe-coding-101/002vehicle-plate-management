/**
 * 车牌管理接口测试
 */
const request = require('supertest');
const app = require('../index');
const { resetDatabase } = require('./setup');

let token;

// 辅助函数：登录并改密获取可用 token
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

describe('Plates Module', () => {
  describe('POST /api/v1/plates - 新增车牌', () => {
    test('新增月租车辆成功', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京A12345',
          ownerName: '张三',
          phone: '13800138000',
          vehicleType: 'monthly',
          monthlyStart: '2026-04-01',
          monthlyEnd: '2026-04-30',
          remark: '测试月租',
        });

      expect(res.status).toBe(201);
      expect(res.body.code).toBe(201);
      expect(res.body.data.plateNumber).toBe('京A12345');
      expect(res.body.data.ownerName).toBe('张三');
      expect(res.body.data.vehicleType).toBe('monthly');
    });

    test('新增临时车辆成功', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京B67890',
          ownerName: '李四',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(201);
      expect(res.body.data.vehicleType).toBe('temporary');
      expect(res.body.data.monthlyStart).toBeNull();
    });

    test('新能源绿牌（8位）新增成功', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京AD12345',
          ownerName: '王五',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(201);
      expect(res.body.data.plateNumber).toBe('京AD12345');
    });

    test('失败 - 车牌号格式错误', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: 'ABC123',
          ownerName: '赵六',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('车牌号格式');
    });

    test('失败 - 车牌号已存在', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京A12345',
          ownerName: '张三',
          vehicleType: 'monthly',
          monthlyStart: '2026-04-01',
          monthlyEnd: '2026-04-30',
        });

      expect(res.status).toBe(409);
      expect(res.body.code).toBe(409);
    });

    test('失败 - 缺少必填字段 ownerName', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京C11111',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('业主姓名');
    });

    test('失败 - 缺少必填字段 plateNumber', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          ownerName: '测试',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(400);
    });

    test('失败 - 无效的 vehicleType', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京D22222',
          ownerName: '测试',
          vehicleType: 'invalid',
        });

      expect(res.status).toBe(400);
    });

    test('失败 - 月租车辆缺少有效期', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京E33333',
          ownerName: '测试',
          vehicleType: 'monthly',
        });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('有效期');
    });

    test('车牌号自动转大写并去除空格', async () => {
      const res = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: ' 京f44444 ',
          ownerName: '测试',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(201);
      expect(res.body.data.plateNumber).toBe('京F44444');
    });
  });

  describe('GET /api/v1/plates - 获取车牌列表', () => {
    test('获取列表成功（分页）', async () => {
      const res = await request(app)
        .get('/api/v1/plates?page=1&pageSize=10')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.list).toBeInstanceOf(Array);
      expect(res.body.data.total).toBeGreaterThan(0);
      expect(res.body.data.page).toBe(1);
      expect(res.body.data.pageSize).toBe(10);
    });

    test('按关键词搜索', async () => {
      const res = await request(app)
        .get('/api/v1/plates?keyword=张三')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.list.length).toBeGreaterThan(0);
      expect(res.body.data.list[0].ownerName).toContain('张三');
    });

    test('按 vehicleType 筛选', async () => {
      const res = await request(app)
        .get('/api/v1/plates?vehicleType=monthly')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      res.body.data.list.forEach(item => {
        expect(item.vehicleType).toBe('monthly');
      });
    });

    test('无效 pageSize 默认 20', async () => {
      const res = await request(app)
        .get('/api/v1/plates?pageSize=99')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.pageSize).toBe(20);
    });
  });

  describe('GET /api/v1/plates/:id - 获取车牌详情', () => {
    test('获取详情成功', async () => {
      // 先获取列表拿到 id
      const listRes = await request(app)
        .get('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`);
      const plateId = listRes.body.data.list[0].id;

      const res = await request(app)
        .get(`/api/v1/plates/${plateId}`)
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.id).toBe(plateId);
      expect(res.body.data.plateNumber).toBeDefined();
    });

    test('获取不存在车牌返回 404', async () => {
      const res = await request(app)
        .get('/api/v1/plates/99999')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(404);
    });
  });

  describe('PUT /api/v1/plates/:id - 编辑车牌', () => {
    test('更新车牌信息成功', async () => {
      const listRes = await request(app)
        .get('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`);
      const firstPlate = listRes.body.data.list[0];
      const plateId = firstPlate.id;
      const currentPlateNumber = firstPlate.plateNumber;

      const res = await request(app)
        .put(`/api/v1/plates/${plateId}`)
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: currentPlateNumber,
          ownerName: '张三更新',
          phone: '13900139000',
          vehicleType: 'monthly',
          monthlyStart: '2026-04-01',
          monthlyEnd: '2026-04-30',
          remark: '已更新',
        });

      expect(res.status).toBe(200);
      expect(res.body.data.ownerName).toBe('张三更新');
      expect(res.body.data.remark).toBe('已更新');
    });

    test('更新不存在车牌返回 404', async () => {
      const res = await request(app)
        .put('/api/v1/plates/99999')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京Z99999',
          ownerName: '不存在',
          vehicleType: 'temporary',
        });

      expect(res.status).toBe(404);
    });
  });

  describe('DELETE /api/v1/plates/:id - 删除车牌', () => {
    test('删除车牌成功', async () => {
      // 先新增一个用于删除
      const createRes = await request(app)
        .post('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`)
        .send({
          plateNumber: '京G55555',
          ownerName: '待删除',
          vehicleType: 'temporary',
        });
      const plateId = createRes.body.data.id;

      const res = await request(app)
        .delete(`/api/v1/plates/${plateId}`)
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.message).toContain('删除成功');
    });

    test('删除不存在车牌返回 404', async () => {
      const res = await request(app)
        .delete('/api/v1/plates/99999')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(404);
    });
  });

  describe('GET /api/v1/plates/search - 搜索车牌（自动补全）', () => {
    test('按车牌号前缀搜索成功', async () => {
      const res = await request(app)
        .get('/api/v1/plates/search?q=京A')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data).toBeInstanceOf(Array);
    });

    test('搜索关键词为空返回 400', async () => {
      const res = await request(app)
        .get('/api/v1/plates/search?q=')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(400);
    });
  });
});
