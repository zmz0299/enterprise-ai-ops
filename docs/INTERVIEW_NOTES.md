# Enterprise AI Operations 面试复盘与学习笔记

> 本文档按开发阶段持续更新，**只记录实际亲手实现、运行并验证过的内容**，便于复习与面试准备。

---

## Phase 1：基础工程与全栈后端（Task 01 ~ Task 08）

### 1. 本阶段学习并落地了什么

- **Task 01**：Python 独立虚拟环境（`.venv`）、FastAPI 应用创建、Uvicorn ASGI 服务启动、`GET /` 与 `GET /health`、Pytest + `TestClient` 自动化测试。
- **Task 02**：`pydantic-settings` + `.env` / `.env.example` 统一配置管理、`APIRouter` `/api/v1` 版本化路由分层、Pydantic v2 `response_model` 数据契约、`Depends` 依赖注入与测试覆盖清理。
- **Task 03**：Docker Desktop（WSL 2）、Docker Compose 启动 `pgvector/pgvector:pg16` 持久化容器、SQLAlchemy 2.0 `Engine` 连接池 / `SessionLocal` / `get_db()`、Alembic 数据库迁移初始化、`GET /api/v1/health/db` 就绪检查与 `503` Mock 故障测试。
- **Task 04**：`users` 表 ORM 模型与首个 Alembic 迁移（`5ce761929c83`）、`pwdlib[argon2]` 密码哈希、`PyJWT` 访问令牌签发与验签、`API -> Service -> Repository -> DB` 分层落地、注册/登录/`/me` 接口与 Savepoint 事务回滚测试隔离。
- **Task 05**：RBAC 基于角色的访问控制（`UserRole` 枚举 + 通用 `require_roles(*allowed_roles)` 依赖工厂）、管理员用户管理接口（列表/改角色/启停账号）、防管理员自锁保护与停用账号旧 JWT 即时失效机制。
- **Task 06**：`incidents` 故障表 ORM 模型（含外键 `RESTRICT`/`SET NULL` 与预留 `JSONB` / `graph_thread_id`）及 Alembic 迁移（`8de6e98e1d15`）、故障 CRUD、`PATCH` 局部更新（`exclude_unset=True`）与**数据级权限隔离**（员工仅见自己提交的故障，越权看他人返回 `403`）。
- **Task 07**：后端 `CORSMiddleware` 跨域白名单、React 19 + TypeScript + Vite + Ant Design + React Router + TanStack Query + Axios 前端工程（Axios 自动带 Bearer Token 拦截器、登录/注册页、路由守卫、故障提交弹窗、条件筛选分页列表、详情抽屉与前后端真机联调）。
- **Task 08**：后端 `Dockerfile`（分层缓存 + 自动 `alembic upgrade head` + `0.0.0.0` 监听）、前端多阶段 `Dockerfile`（Node 20 编译 + Nginx 托管与 `try_files` 路由回退）、三容器 `docker-compose.yml` 一键部署与健康检查联动。

---

### 2. 重要技术原理（核心记忆点）

1. **FastAPI 与 Uvicorn 分工**：Uvicorn 是 ASGI 服务器，负责监听网络端口和解析 HTTP 连接；FastAPI 负责路由匹配、Pydantic 校验、依赖注入与 JSON 序列化。
2. **Pydantic `response_model` 防泄露**：作为接口出口白名单筛子，即便 ORM 对象包含 `password_hash`，响应序列化时也会自动剔除未在响应模型中声明的字段。
3. **Fail-Fast 配置校验与路径定位**：`Settings` 使用 `Literal["development", "testing", "production"]` 在启动期阻断拼写错误；使用 `Path(__file__).resolve().parents[3] / ".env"` 基于源码文件绝对定位，避免受终端启动目录影响。
4. **连接池与 `yield` + `finally: db.close()`**：每个请求从连接池借出独立 `Session`，结束时必须归还，防止**连接泄漏导致连接池耗尽**；同步 SQLAlchemy 路由使用普通 `def`，由 FastAPI 自动派发至线程池避免阻塞事件循环。
5. **Argon2 不可逆哈希与 JWT 签名**：密码单向哈希防拖库，登录时用相同算法重新计算比对；JWT `Payload` 仅为 Base64 编码（绝不放密码），防篡改依赖服务端私钥签名，且每次鉴权回查数据库 `is_active` 使停用账号即时生效。
6. **认证（401） vs RBAC 鉴权（403） vs 数据级权限隔离**：401 验证“你是谁”，403 验证“岗位角色或资源归属是否允许操作”；前端路由守卫仅优化交互体验，真正安全边界永远在后端。
7. **浏览器 CORS 与前端环境变量安全**：同源策略由浏览器强制执行，跨端口请求需后端显式配置 `CORSMiddleware` 白名单；前端打包产物在浏览器 F12 中完全可见，仅 `VITE_` 前缀变量会注入前端，绝不可存放密钥。
8. **Docker 分层缓存、容器内网 DNS 与多阶段构建**：先 `COPY requirements.txt` 再 `COPY . .` 复用依赖层缓存；容器内互访使用 Compose 服务名（如 `@postgres:5432`）而非 `localhost`；前端通过 Node 构建阶段产出 `dist/` 后拷贝至轻量 Nginx，配合 `try_files $uri $uri/ /index.html` 防止单页应用刷新报 404。

---

### 3. 关键代码位置索引

| 模块 | 关键文件 |
| :--- | :--- |
| 应用入口与 CORS | `backend/app/main.py` |
| 统一配置与安全工具 | `backend/app/core/config.py`、`backend/app/core/security.py` |
| 数据库引擎与迁移 | `backend/app/db/base.py`、`backend/app/db/session.py`、`backend/migrations/env.py` |
| ORM 表模型 | `backend/app/models/user.py`、`backend/app/models/incident.py` |
| 认证与 RBAC 守卫 | `backend/app/api/deps.py`、`backend/app/services/auth_service.py`、`backend/app/services/user_service.py` |
| 故障 CRUD 与数据隔离 | `backend/app/repositories/incident_repository.py`、`backend/app/services/incident_service.py`、`backend/app/api/v1/incidents.py` |
| 前端网络层与页面 | `frontend/src/api/client.ts`、`frontend/src/components/ProtectedRoute.tsx`、`frontend/src/pages/LoginPage.tsx`、`frontend/src/pages/IncidentsPage.tsx` |
| 容器化与编排 | `backend/Dockerfile`、`frontend/Dockerfile`、`frontend/nginx.conf`、`docker-compose.yml` |
| 自动化测试（41 项） | `backend/tests/test_health.py`、`test_config.py`、`test_db_health.py`、`test_auth.py`、`test_rbac.py`、`test_incidents.py` |

---

### 4. 真实遇到的问题与解决方案

1. **8000 端口被本机进程占用（`[Errno 10048]`）**：后端开发与容器宿主机映射统一改用 `8001` 端口，并在 `.env.example` 中参数化配置。
2. **Windows 代理环境下 `wsl --update` 报“不能访问网络位置”**：改从微软官方 WSL GitHub Releases 下载离线 `.x64.msi` 安装包完成安装。
3. **Docker Desktop 报 `Virtualization is disabled in firmware`**：重启进入主板 BIOS 开启 CPU 硬件虚拟化（VT-x / SVM），首次启动等待 WSL 2 虚拟磁盘初始化完成。
4. **`.env` 写入 `JWT_*` 后测试仍报 `AttributeError`**：因 `SettingsConfigDict(extra="ignore")` 忽略了未声明字段，在 `config.py` 的 `Settings` 类中补齐对应属性后恢复正常。
5. **`router.py` 重复导入 `users` 导致 `/api/v1/incidents` 全报 404**：通过 OpenAPI `Duplicate Operation ID` 警告快速定位并修正为导入 `app.api.v1.incidents`。
6. **前端联调写入真实数据后，分页测试 `assert total == 2` 失败**：将测试改为先读取基线总数 `before_total`，使用 `before_total + 2` 增量断言，消除对空表的脆弱依赖。

---

### 5. Phase 1 面试高频问题自查

1. FastAPI、Uvicorn、Pydantic、SQLAlchemy、Alembic 各自职责是什么？
2. 为什么数据库 Session 必须在 `finally` 中关闭？连接池耗尽是怎么发生的？
3. 为什么不把数据库连接密码写进 `alembic.ini`？如何安全管理多环境配置？
4. Argon2 不可逆哈希如何在登录时验证密码？JWT 的 Payload 可以存敏感信息吗？
5. 认证（401）和 RBAC 鉴权（403）有什么区别？如果停用离职员工账号，如何让未过期的旧 JWT 立即失效？
6. 除了角色级权限，你们项目如何实现“员工只能看自己故障、工程师看全公司故障”的数据级权限隔离？
7. 为什么浏览器调用后端需要 CORS，而移动端 App 不需要？前端环境变量为何不能放私钥？
8. Dockerfile 为什么要先复制 `requirements.txt` 再复制业务代码？Docker Compose 中后端连数据库为什么写 `@postgres:5432`？Nginx 托管 React 为什么要加 `try_files`？

---

### 6. 尚未完全巩固、后续需抽查的内容

- 用自己的话流利口述：**FastAPI 与 Uvicorn 分工**、**Mock 替身测试（`dependency_overrides` 测 503）**、**Argon2 哈希与 JWT 签名防伪机制**、**RBAC 与数据级权限区别**、**Dockerfile 分层缓存与容器内网 DNS**。
- 下一阶段（Phase 2）将进入全新的 **RAG 企业知识库**（文档解析、切片、Embedding、`pgvector` 向量检索与引用溯源）。
