const jwt = require('jsonwebtoken');

function authMiddleware(req, res, next) {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return res.status(401).json({ code: 401, message: '未认证，请先登录', data: null });
  }

  const token = authHeader.split(' ')[1];
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    return res.status(401).json({ code: 401, message: '认证已过期，请重新登录', data: null });
  }
}

// 保留中间件挂载点，当前版本不再强制首次改密
function forceChangePasswordMiddleware(req, res, next) {
  next();
}

module.exports = { authMiddleware, forceChangePasswordMiddleware };
