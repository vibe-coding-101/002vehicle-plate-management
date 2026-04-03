const { loadEnv } = require('./config/loadEnv');
loadEnv();

const express = require('express');
const helmet = require('helmet');
const cors = require('cors');
const rateLimit = require('express-rate-limit');
const { initDatabase } = require('./db/init');
const { errorHandler, notFoundHandler } = require('./middleware/errorHandler');
const authRoutes = require('./routes/auth');
const platesRoutes = require('./routes/plates');
const recordsRoutes = require('./routes/records');
const statsRoutes = require('./routes/stats');
const settingsRoutes = require('./routes/settings');

const app = express();
const PORT = process.env.PORT || 3000;

// 安全中间件
app.use(helmet({
  contentSecurityPolicy: false,
  hsts: false,
}));

// CORS 配置：开发环境允许 localhost:5173
app.use(cors({
  origin: process.env.CORS_ORIGIN || 'http://localhost:5173',
  credentials: true,
}));

// 请求体大小限制
app.use(express.json({ limit: '1mb' }));
app.use(express.urlencoded({ extended: true, limit: '1mb' }));

// 全局速率限制：每 IP 每分钟 120 次
app.use(rateLimit({
  windowMs: 60 * 1000,
  max: 120,
  standardHeaders: true,
  legacyHeaders: false,
  message: { code: 429, message: '请求过于频繁，请稍后再试', data: null },
}));

// 初始化数据库
initDatabase();

// Docker / 反向代理健康检查
app.get('/api/v1/health', (req, res) => {
  res.json({
    code: 200,
    message: 'success',
    data: {
      status: 'ok',
    },
  });
});

// 注册路由
app.use('/api/v1/auth', authRoutes);
app.use('/api/v1/plates', platesRoutes);
app.use('/api/v1/records', recordsRoutes);
app.use('/api/v1/stats', statsRoutes);
app.use('/api/v1/settings', settingsRoutes);

// 404 处理
app.use(notFoundHandler);

// 全局错误处理
app.use(errorHandler);

module.exports = app;

// 启动服务（测试环境不自动启动）
if (process.env.NODE_ENV !== 'test') {
  app.listen(PORT, () => {
    console.log(`[Server] Vehicle plate management server running on port ${PORT}`);
    console.log(`[Server] API base URL: http://localhost:${PORT}/api/v1`);
  });
}
