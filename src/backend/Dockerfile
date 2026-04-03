FROM node:20-alpine

# better-sqlite3 编译依赖
RUN apk add --no-cache python3 make g++

WORKDIR /app

# Set npm mirror (Alibaba Cloud)
RUN npm config set registry https://registry.npmmirror.com

# 先复制依赖声明，利用 Docker 缓存
COPY package.json package-lock.json ./
RUN npm ci --only=production

# 复制应用代码
COPY . .

# 创建数据目录（SQLite 文件将在此）
RUN mkdir -p /app/db

# 暴露端口
EXPOSE 3000

# 生产环境启动
ENV NODE_ENV=production
CMD ["node", "index.js"]
