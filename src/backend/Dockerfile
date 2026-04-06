FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# ── pip 源 ──────────────────────────────────────────────────────
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/ \
 && pip config set global.trusted-host mirrors.aliyun.com


# ── 安装 uv，同时给 uv 设置 index ───────────────────────────────
RUN python -m pip install --no-cache-dir uv==0.9.11

# ── uv 源：写入项目级配置（优先级最高）────────────────────────────
ENV UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
ENV UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/


COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --frozen

COPY . .

EXPOSE 3000
ENV NODE_ENV=production
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]