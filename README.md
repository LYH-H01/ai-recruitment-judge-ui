# AI招聘审美官 · 候选人档案系统

> 基于 qwenpaw AI 审美官智能体的企业级候选人评价管理平台。

![Tech Stack](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)
![Tech Stack](https://img.shields.io/badge/Frontend-React+Ant%20Design-1677ff?logo=react)
![Tech Stack](https://img.shields.io/badge/Database-PostgreSQL-336791?logo=postgresql)
![Tech Stack](https://img.shields.io/badge/Cache-Redis-DC382D?logo=redis)

---

## 系统架构

```
HR Web界面 (React + Ant Design)
    ↓ HTTP
FastAPI 业务后端
    ↓
AI Task 任务队列 (Celery + Redis)
    ↓
AI Worker
    ↓ HTTP
qwenpaw AI审美官服务
    ↓
返回 AI 分析结果 → PostgreSQL 入库 → Web 页面展示
```

## 功能特性

### 已实现（MVP）

- ✅ **候选人管理** — 候选人创建、信息编辑、状态流转
- ✅ **简历管理** — 上传（PDF/DOC/TXT）、文本提取、AI 筛选触发
- ✅ **面试评价** — 初试/复试/终试记录创建、AI 评价触发
- ✅ **AI 任务跟踪** — 任务状态轮询、失败重试
- ✅ **报告展示** — Markdown 渲染、结构化评分可视化
- ✅ **版本管理** — AI 评价结果版本化，保留历史
- ✅ **状态时间线** — 候选人全流程状态变更记录
- ✅ **用户认证** — JWT 登录

### 规划中

- 🔲 对话式修正 — HR 对 AI 评价进行修正并确认入档
- 🔲 试用期评价 / 答辩评价 / 转正评价 / 季度盘点
- 🔲 人才画像沉淀
- 🔲 多用户角色与权限管理
- 🔲 操作审计日志

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | React 19 + TypeScript |
| UI 组件 | Ant Design 5 |
| 状态管理 | Zustand |
| 构建工具 | Vite 6 |
| 后端框架 | FastAPI (Python 3.12) |
| 数据库 | PostgreSQL 16 |
| 缓存/队列 | Redis 7 + Celery |
| AI 服务 | qwenpaw (HTTP 接入) |
| 部署 | Docker Compose / 裸金属 |

## 快速开始

### 前置条件

- Node.js 20+
- Python 3.11+
- PostgreSQL 16+
- Redis 7+

### 1. 环境配置

```bash
cp .env.example .env
# 编辑 .env 中的数据库连接和 AI 服务配置
```

### 2. 后端启动

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .

# 数据库迁移
alembic upgrade head

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173 ，默认账号: `admin` / `admin123`

### 4. Docker Compose 部署

```bash
docker-compose up -d
```

## 项目结构

```
ai-recruitment-judge/
├── backend/           # FastAPI 后端
│   ├── app/
│   │   ├── api/       # API 路由
│   │   ├── core/      # 配置、安全、日志
│   │   ├── db/        # 数据库会话
│   │   ├── models/    # SQLAlchemy 模型
│   │   ├── schemas/   # Pydantic 模式
│   │   ├── services/  # 业务逻辑
│   │   ├── integrations/qwenpaw/  # AI 服务接入
│   │   ├── workers/   # Celery 异步任务
│   │   └── utils/     # 工具函数
│   └── alembic/       # 数据库迁移
├── frontend/          # React 前端
│   └── src/
│       ├── api/       # API 客户端
│       ├── app/       # 路由与布局
│       ├── components/# 可复用组件
│       ├── pages/     # 页面
│       ├── stores/    # 状态管理
│       ├── styles/    # 全局样式
│       └── types/     # TypeScript 类型
├── deploy/            # 部署配置
│   ├── nginx/
│   ├── systemd/
│   └── scripts/
├── docs/              # 设计文档
├── storage/           # 本地存储
└── docker-compose.yml
```

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/auth/login | 用户登录 |
| GET | /api/v1/candidates | 候选人列表 |
| POST | /api/v1/candidates | 创建候选人 |
| GET | /api/v1/candidates/{id} | 候选人详情 |
| PATCH | /api/v1/candidates/{id} | 更新候选人 |
| GET | /api/v1/candidates/{id}/timeline | 状态时间线 |
| POST | /api/v1/candidates/{id}/resumes/upload | 上传简历 |
| POST | /api/v1/resumes/{id}/analyze | AI 分析简历 |
| POST | /api/v1/candidates/{id}/interviews | 创建面试记录 |
| POST | /api/v1/interviews/{id}/evaluate | AI 评价面试 |
| POST | /api/v1/revisions | 创建修正会话 |
| POST | /api/v1/revisions/{id}/apply | 确认修正入档 |
| GET | /api/v1/ai-tasks/{id} | 查询 AI 任务 |
| POST | /api/v1/ai-tasks/{id}/retry | 重试 AI 任务 |

## License

MIT
