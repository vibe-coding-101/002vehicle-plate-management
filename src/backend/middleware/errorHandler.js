function errorHandler(err, req, res, next) {
  console.error('[Error]', err.message || err);

  // 已由其他中间件发送响应则跳过
  if (res.headersSent) {
    return next(err);
  }

  const statusCode = err.statusCode || 500;
  const message = statusCode === 500 ? '服务器内部错误' : (err.message || '服务器内部错误');

  res.status(statusCode).json({
    code: statusCode,
    message,
    data: null,
  });
}

// 404 处理
function notFoundHandler(req, res) {
  res.status(404).json({
    code: 404,
    message: '接口不存在',
    data: null,
  });
}

module.exports = { errorHandler, notFoundHandler };
