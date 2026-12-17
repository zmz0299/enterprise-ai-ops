# Enterprise AI Operations & Incident Management Platform

企业级智能 IT 运维与故障处理 Agent 平台。

## 当前进度（Phase 1 已全部完成：8 / 8 ✅）

- **Task 01**：Python 虚拟环境与 FastAPI 最小后端服务（`GET /`、`GET /health` 与基础自动化测试）。
- **Task 02**：统一配置管理（`.env` + `pydantic-settings`）、`APIRouter` 路由分层（`/api/v1`）与 Pydantic v2 响应模型。
- **Task 03**：PostgreSQL 16（Docker `pgvector` 镜像）、SQLAlchemy 2.0 连接与会话管理、Alembic 迁移初始化及数据库连通性检查（`GET /api/v1/health/db`）。
- **Task 04**：`users` 用户表模型、首次 Alembic 自动迁移、Argon2 密码哈希、用户注册/登录与 JWT 认证接口（`/api/v1/auth/register`、`/login`、`/me`）。
- **Task 05**：RBAC 角色权限控制（通用 `require_roles` 权限守卫与管理员用户管理接口 `/api/v1/users`）。
- **Task 06**：`incidents` 故障表模型、Alembic 迁移与带数据级权限隔离的故障 CRUD 接口（`/api/v1/incidents`）。
- **Task 07**：React + TypeScript + Vite + Ant Design 前端基础界面（注册/登录、故障提交、列表筛选与详情抽屉）及前后端 CORS 联调。
- **Task 08**：前后端 `Dockerfile`（含前端 Node + Nginx 多阶段构建）、三容器 `docker-compose.yml` 一键部署及 Phase 1 学习笔记归档（`docs/INTERVIEW_NOTES.md`）。

## 目录结构（Phase 1 完成态）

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
│   ├── .dockerignore
│   ├── alembic.ini
│   ├── Dockerfile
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
│   ├── .dockerignore
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
│   └── INTERVIEW_NOTES.md
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## 快速开始

### 方式一：Docker Compose 一键全栈部署（推荐体验）

> 仅需安装 Docker Desktop，即可一键拉起 PostgreSQL 16 (`pgvector`) + FastAPI 后端（自动执行 Alembic 迁移）+ React Nginx 前端。

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

启动完成后直接访问：
- **前端界面**：`http://localhost:3000`
- **后端 API 文档（Swagger UI）**：`http://127.0.0.1:8001/docs`
- **数据库就绪检查**：`http://127.0.0.1:8001/api/v1/health/db`

停止容器（数据保留在 `postgres_data` 数据卷中）：

```powershell
docker compose down
```

---

### 方式二：本地热重载开发模式（Windows PowerShell）

> 环境要求：Python 3.11+（3.11.6 与 3.12 均兼容）、Node.js 20+、Docker Desktop。

#### 1. 仅启动数据库容器

```powershell
Copy-Item .env.example .env
docker compose up -d postgres
docker compose ps
```

#### 2. 启动后端与运行自动化测试

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head

# 运行全量 41 项自动化测试
python -m pytest -v

# 启动后端开发服务（支持热重载）
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

#### 3. 启动前端开发服务

另开一个终端进入 `frontend` 目录：

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

浏览器访问 `http://localhost:5173` 即可进行热重载开发联调。
