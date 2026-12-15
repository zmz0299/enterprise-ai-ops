# Enterprise AI Operations & Incident Management Platform

企业级智能 IT 运维与故障处理 Agent 平台。

## 当前进度

- **Task 01**：Python 虚拟环境与 FastAPI 最小后端服务（`GET /`、`GET /health` 与基础自动化测试）。
- **Task 02**：统一配置管理（`.env` + `pydantic-settings`）、`APIRouter` 路由分层（`/api/v1`）与 Pydantic v2 响应模型。
- **Task 03**：PostgreSQL 16（Docker `pgvector` 镜像）、SQLAlchemy 2.0 连接与会话管理、Alembic 迁移初始化及数据库连通性检查（`GET /api/v1/health/db`）。
- **Task 04**：`users` 用户表模型、首次 Alembic 自动迁移、Argon2 密码哈希、用户注册/登录与 JWT 认证接口（`/api/v1/auth/register`、`/login`、`/me`）。

## 目录结构（当前阶段）

```text
enterprise-ai-ops/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── health.py
│   │   │       └── router.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   └── config.py
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── health.py
│   │   ├── __init__.py
│   │   └── main.py
│   ├── migrations/
│   │   ├── versions/
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── tests/
│   │   ├── test_config.py
│   │   ├── test_db_health.py
│   │   └── test_health.py
│   ├── alembic.ini
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## 快速开始（Windows PowerShell）

> Python 版本要求：Python 3.11+（本项目在 3.11.6 与 3.12 上均兼容）。

### 1. 准备环境变量文件并启动 PostgreSQL 容器

在项目根目录执行：

```powershell
Copy-Item .env.example .env
docker compose up -d
docker compose ps
```

确认 `enterprise-ai-ops-postgres` 状态变为 `healthy`。

### 2. 创建并激活虚拟环境

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. 安装依赖

```powershell
pip install -r requirements.txt
```

### 4. 检查 Alembic 迁移状态

在 `backend` 目录下运行：

```powershell
alembic current
alembic check
alembic upgrade head
alembic current
```

### 5. 启动后端服务

在 `backend` 目录下运行（如 `8000` 端口被占用，可改为 `--port 8001`）：

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- 根路径：`http://127.0.0.1:8000/`
- 根路径健康检查：`http://127.0.0.1:8000/health`
- v1 版本健康检查：`http://127.0.0.1:8000/api/v1/health`
- 数据库连通性检查：`http://127.0.0.1:8000/api/v1/health/db`
- 交互式 API 文档（Swagger UI）：`http://127.0.0.1:8000/docs`

### 6. 运行自动化测试

在 `backend` 目录下运行：

```powershell
python -m pytest -v
```