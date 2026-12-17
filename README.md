# Enterprise AI Operations & Incident Management Platform

企业级智能 IT 运维与故障处理 Agent 平台。

## 当前进度（Phase 1：7 / 8）

- **Task 01**：Python 虚拟环境与 FastAPI 最小后端服务（`GET /`、`GET /health` 与基础自动化测试）。
- **Task 02**：统一配置管理（`.env` + `pydantic-settings`）、`APIRouter` 路由分层（`/api/v1`）与 Pydantic v2 响应模型。
- **Task 03**：PostgreSQL 16（Docker `pgvector` 镜像）、SQLAlchemy 2.0 连接与会话管理、Alembic 迁移初始化及数据库连通性检查（`GET /api/v1/health/db`）。
- **Task 04**：`users` 用户表模型、首次 Alembic 自动迁移、Argon2 密码哈希、用户注册/登录与 JWT 认证接口（`/api/v1/auth/register`、`/login`、`/me`）。
- **Task 05**：RBAC 角色权限控制（通用 `require_roles` 权限守卫与管理员用户管理接口 `/api/v1/users`）。
- **Task 06**：`incidents` 故障表模型、Alembic 迁移与带数据级权限隔离的故障 CRUD 接口（`/api/v1/incidents`）。
- **Task 07**：React + TypeScript + Vite + Ant Design 前端基础界面（注册/登录、故障提交、列表筛选与详情抽屉）及前后端 CORS 联调。

## 目录结构（当前阶段）

```text
enterprise-ai-ops/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── health.py
│   │   │       ├── incidents.py
│   │   │       ├── router.py
│   │   │       └── users.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   ├── db/
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── models/
│   │   │   ├── incident.py
│   │   │   └── user.py
│   │   ├── repositories/
│   │   │   ├── incident_repository.py
│   │   │   └── user_repository.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── health.py
│   │   │   ├── incident.py
│   │   │   └── user.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── incident_service.py
│   │   │   └── user_service.py
│   │   └── main.py
│   ├── migrations/
│   │   ├── versions/
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── tests/
│   │   ├── test_auth.py
│   │   ├── test_config.py
│   │   ├── test_db_health.py
│   │   ├── test_health.py
│   │   ├── test_incidents.py
│   │   └── test_rbac.py
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── auth.ts
│   │   │   ├── client.ts
│   │   │   └── incidents.ts
│   │   ├── components/
│   │   │   └── ProtectedRoute.tsx
│   │   ├── pages/
│   │   │   ├── IncidentsPage.tsx
│   │   │   └── LoginPage.tsx
│   │   ├── types/
│   │   │   └── api.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   └── package.json
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## 快速开始（Windows PowerShell）

> 环境要求：Python 3.11+（3.11.6 与 3.12 均兼容）、Node.js 20+、Docker Desktop。

### 1. 准备环境变量文件并启动 PostgreSQL 容器

在项目根目录执行：

```powershell
Copy-Item .env.example .env
docker compose up -d
docker compose ps
```

确认 `enterprise-ai-ops-postgres` 状态变为 `healthy`。

### 2. 初始化后端环境与数据库迁移

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
```

### 3. 启动后端服务与运行测试

```powershell
# 运行全量后端自动化测试
python -m pytest -v

# 启动后端 API（若 8000 被占用使用 8001）
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

后端接口入口：
- 交互式 API 文档（Swagger UI）：`http://127.0.0.1:8001/docs`
- 健康检查：`http://127.0.0.1:8001/health`、`http://127.0.0.1:8001/api/v1/health/db`

### 4. 启动前端开发服务

另开一个终端进入 `frontend` 目录：

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

浏览器访问 `http://localhost:5173` 即可体验注册/登录、提交故障、筛选列表与查看故障详情。
