# Enterprise AI Operations & Incident Management Platform

企业级智能 IT 运维与故障处理 Agent 平台。

## 当前进度

- **Task 01**：Python 虚拟环境与 FastAPI 最小后端服务（`GET /`、`GET /health` 与基础自动化测试）。
- **Task 02**：统一配置管理（`.env` + `pydantic-settings`）、`APIRouter` 路由分层（`/api/v1`）与 Pydantic v2 响应模型。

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
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── health.py
│   │   ├── __init__.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_config.py
│   │   └── test_health.py
│   └── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 快速开始（Windows PowerShell）

> Python 版本要求：Python 3.11+（本项目在 3.11.6 与 3.12 上均兼容）。

### 1. 准备环境变量文件（可选）

在项目根目录复制配置模板（不复制时将自动使用默认配置）：

```powershell
Copy-Item .env.example .env
```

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

### 4. 启动后端服务

在 `backend` 目录下运行（如 `8000` 端口被占用，可改为 `--port 8001`）：

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- 根路径：`http://127.0.0.1:8000/`
- 根路径健康检查：`http://127.0.0.1:8000/health`
- v1 版本健康检查：`http://127.0.0.1:8000/api/v1/health`
- 交互式 API 文档（Swagger UI）：`http://127.0.0.1:8000/docs`

### 5. 运行自动化测试

在 `backend` 目录下运行：

```powershell
python -m pytest -v
```
