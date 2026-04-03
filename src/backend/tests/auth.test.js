/**
 * 认证接口测试
 */
const request = require('supertest');
const app = require('../index');
const { resetDatabase, getDb } = require('./setup');

// 每个测试套件前重置数据库
beforeAll(() => {
  resetDatabase();
});

describe('Auth Module', () => {
  describe('POST /api/v1/auth/login - 管理员登录', () => {
    test('登录成功 - 返回 token，且不再返回首次改密标记', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'admin123' });

      expect(res.status).toBe(200);
      expect(res.body.code).toBe(200);
      expect(res.body.data.token).toBeDefined();
      expect(res.body.data.expiresIn).toBe(86400);
      expect(res.body.data.forceChangePassword).toBeUndefined();
    });

    test('登录失败 - 用户名不存在', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'nonexist', password: 'admin123' });

      expect(res.status).toBe(401);
      expect(res.body.code).toBe(401);
      expect(res.body.message).toContain('用户名或密码错误');
    });

    test('登录失败 - 密码错误', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'wrongpassword' });

      expect(res.status).toBe(401);
      expect(res.body.code).toBe(401);
    });

    test('登录失败 - 用户名为空', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ password: 'admin123' });

      expect(res.status).toBe(400);
      expect(res.body.code).toBe(400);
    });

    test('登录失败 - 密码为空', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin' });

      expect(res.status).toBe(400);
      expect(res.body.code).toBe(400);
    });
  });

  describe('PUT /api/v1/auth/password - 修改密码', () => {
    let token;

    beforeAll(async () => {
      // 先登录获取 token
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'admin123' });
      token = res.body.data.token;
    });

    test('修改密码成功', async () => {
      const res = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${token}`)
        .send({
          currentPassword: 'admin123',
          newPassword: 'newpass123',
          confirmPassword: 'newpass123',
        });

      expect(res.status).toBe(200);
      expect(res.body.code).toBe(200);
      expect(res.body.message).toContain('密码修改成功');
    });

    test('修改密码后可用新密码登录', async () => {
      const res = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'newpass123' });

      expect(res.status).toBe(200);
      expect(res.body.data.forceChangePassword).toBeUndefined();
    });

    test('修改密码失败 - 旧密码错误', async () => {
      // 用新密码登录获取 token
      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'newpass123' });
      const newToken = loginRes.body.data.token;

      const res = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${newToken}`)
        .send({
          currentPassword: 'wrongoldpass',
          newPassword: 'another123',
          confirmPassword: 'another123',
        });

      expect(res.status).toBe(401);
      expect(res.body.code).toBe(401);
      expect(res.body.message).toContain('当前密码错误');
    });

    test('修改密码失败 - 新密码少于 6 位', async () => {
      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'newpass123' });
      const newToken = loginRes.body.data.token;

      const res = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${newToken}`)
        .send({
          currentPassword: 'newpass123',
          newPassword: '12345',
          confirmPassword: '12345',
        });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('6');
    });

    test('修改密码失败 - 确认密码不一致', async () => {
      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'newpass123' });
      const newToken = loginRes.body.data.token;

      const res = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${newToken}`)
        .send({
          currentPassword: 'newpass123',
          newPassword: 'newpass456',
          confirmPassword: 'different1',
        });

      expect(res.status).toBe(400);
      expect(res.body.message).toContain('不一致');
    });
  });

  describe('鉴权保护', () => {
    test('未登录访问受保护接口返回 401', async () => {
      const res = await request(app)
        .get('/api/v1/plates');

      expect(res.status).toBe(401);
      expect(res.body.code).toBe(401);
    });

    test('无效 Token 访问受保护接口返回 401', async () => {
      const res = await request(app)
        .get('/api/v1/plates')
        .set('Authorization', 'Bearer invalidtoken123');

      expect(res.status).toBe(401);
      expect(res.body.code).toBe(401);
    });

    test('即使数据库中的 forceChangePassword=true，访问业务接口也不再被拦截', async () => {
      resetDatabase();
      const db = getDb();
      db.prepare('UPDATE admin SET force_change_pwd = 1 WHERE username = ?').run('admin');

      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'admin123' });
      const token = loginRes.body.data.token;

      expect(loginRes.body.data.forceChangePassword).toBeUndefined();

      const res = await request(app)
        .get('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
    });

    test('forceChangePassword=true 时仍可访问改密接口', async () => {
      resetDatabase();

      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'admin123' });
      const token = loginRes.body.data.token;

      const res = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${token}`)
        .send({
          currentPassword: 'admin123',
          newPassword: 'newpass123',
          confirmPassword: 'newpass123',
        });

      expect(res.status).toBe(200);
    });

    test('首次改密成功后，当前 token 可继续访问业务接口', async () => {
      resetDatabase();

      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'admin123' });
      const token = loginRes.body.data.token;

      const changeRes = await request(app)
        .put('/api/v1/auth/password')
        .set('Authorization', `Bearer ${token}`)
        .send({
          currentPassword: 'admin123',
          newPassword: 'newpass123',
          confirmPassword: 'newpass123',
        });

      expect(changeRes.status).toBe(200);

      const businessRes = await request(app)
        .get('/api/v1/plates')
        .set('Authorization', `Bearer ${token}`);

      expect(businessRes.status).toBe(200);
    });
  });

  describe('GET /api/v1/auth/me - 获取当前用户信息', () => {
    test('获取用户信息成功', async () => {
      // 使用"修改密码"describe 中已改密后的账号
      // 密码已改为 newpass123
      const loginRes = await request(app)
        .post('/api/v1/auth/login')
        .send({ username: 'admin', password: 'newpass123' });

      // 如果 loginLimiter 锁定了，跳过此测试
      if (loginRes.status !== 200) {
        // 限流锁定，使用上一个 describe 中改密成功返回的 token
        // 需要重新执行改密流程
        resetDatabase();
        const retryLogin = await request(app)
          .post('/api/v1/auth/login')
          .send({ username: 'admin', password: 'admin123' });
        const retryToken = retryLogin.body.data.token;

        await request(app)
          .put('/api/v1/auth/password')
          .set('Authorization', `Bearer ${retryToken}`)
          .send({
            currentPassword: 'admin123',
            newPassword: 'newpass456',
            confirmPassword: 'newpass456',
          });

        const reloginRes = await request(app)
          .post('/api/v1/auth/login')
          .send({ username: 'admin', password: 'newpass456' });
        const newToken = reloginRes.body.data.token;

        const res = await request(app)
          .get('/api/v1/auth/me')
          .set('Authorization', `Bearer ${newToken}`);

        expect(res.status).toBe(200);
        expect(res.body.data.username).toBe('admin');
        expect(res.body.data.forceChangePassword).toBeUndefined();
        return;
      }

      const token = loginRes.body.data.token;

      const res = await request(app)
        .get('/api/v1/auth/me')
        .set('Authorization', `Bearer ${token}`);

      expect(res.status).toBe(200);
      expect(res.body.data.username).toBe('admin');
      expect(res.body.data.forceChangePassword).toBeUndefined();
    });
  });
});
