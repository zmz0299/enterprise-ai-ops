# Enterprise AI Operations & Incident Management Platform

企业级智能 IT 运维与故障处理 Agent 平台。

## 当前进度

- **Task 01**：Python 虚拟环境与 FastAPI 最小后端服务（`GET /`、`GET /health` 与基础自动化测试）。

## 目录结构（Task 01）

```text
enterprise-ai-ops/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── tests/
│   │   └── test_health.py
│   └── requirements.txt
├── .gitignore
└── README.md
```

## 快速开始（Windows PowerShell）

> Python 版本要求：Python 3.11+（本项目在 3.11.6 与 3.12 上均兼容）。

### 1. 创建并激活虚拟环境

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. 安装依赖

```powershell
pip install -r requirements.txt
```

### 3. 启动后端服务

在 `backend` 目录下运行：

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- 根路径：`http://127.0.0.1:8000/`
- 健康检查：`http://127.0.0.1:8000/health`
- 交互式 API 文档（Swagger UI）：`http://127.0.0.1:8000/docs`

### 4. 运行自动化测试

在 `backend` 目录下运行：

```powershell
python -m pytest -v
```
