# 使用轻量级官方 Python 3.11 镜像作为运行底座
FROM python:3.11-slim

# 禁止生成 .pyc 缓存文件，并关闭输出缓冲以便 docker logs 实时打印日志
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 设置容器内工作目录
WORKDIR /app

# 第一层：先单独复制依赖清单并安装，充分利用 Docker 分层缓存加速后续重建
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 第二层：再复制后端业务代码与 Alembic 迁移配置
COPY . .

# 声明容器内部监听的 FastAPI 端口
EXPOSE 8000

# 启动前先自动同步数据库表结构，再以 0.0.0.0 启动 Uvicorn 接收外部请求
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]