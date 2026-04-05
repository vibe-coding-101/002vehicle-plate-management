FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 先复制依赖声明，利用 Docker 缓存
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 3000

# 生产环境启动
ENV NODE_ENV=production
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
