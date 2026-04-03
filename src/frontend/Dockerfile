# ---- 构建阶段 ----
FROM node:20-alpine AS build

WORKDIR /app

# Set npm mirror (Alibaba Cloud)
RUN npm config set registry https://registry.npmmirror.com

# 先复制依赖声明
COPY package.json package-lock.json ./
RUN npm ci

# 复制源码并构建
COPY . .

# 生产环境 API 地址使用相对路径，由 Nginx 反向代理
ENV VITE_API_BASE_URL=/api/v1
RUN npm run build

# ---- 运行阶段 ----
FROM nginx:alpine

# 复制构建产物
COPY --from=build /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
