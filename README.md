# AI招聘审美官 · 候选人档案系统

> 基于 qwenpaw AI 审美官智能体的企业级候选人评价管理平台。

![Tech Stack](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)
![Tech Stack](https://img.shields.io/badge/Frontend-React+Ant%20Design-1677ff?logo=react)
![Tech Stack](https://img.shields.io/badge/Database-PostgreSQL-336791?logo=postgresql)
![Tech Stack](https://img.shields.io/badge/Cache-Redis-DC382D?logo=redis)

---

## 目录

- [系统架构](#系统架构)
- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [环境要求](#环境要求)
- [安装与配置](#安装与配置)
  - [1. Docker 安装与配置](#1-docker-安装与配置)
  - [2. PostgreSQL 安装与配置](#2-postgresql-安装与配置)
  - [3. Redis 安装与配置](#3-redis-安装与配置)
  - [4. 环境变量配置 (.env)](#4-环境变量配置-env)
  - [5. 后端配置](#5-后端配置)
  - [6. 前端配置](#6-前端配置)
  - [7. Nginx 配置](#7-nginx-配置)
  - [8. Celery 异步任务配置](#8-celery-异步任务配置)
  - [9. AI 服务 (qwenpaw) 配置](#9-ai-服务-qwenpaw-配置)
  - [10. Alembic 数据库迁移配置](#10-alembic-数据库迁移配置)
- [启动方式](#启动方式)
  - [方式一：Docker Compose 一键部署（推荐）](#方式一docker-compose-一键部署推荐)
  - [方式二：裸金属部署（开发环境）](#方式二裸金属部署开发环境)
  - [方式三：systemd 生产部署](#方式三systemd-生产部署)
- [验证部署](#验证部署)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [License](#license)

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

## 环境要求

| 组件 | 版本要求 | 用途 |
|------|----------|------|
| Docker & Docker Compose | Docker 24+ / Compose 2.20+ | 容器化部署（推荐） |
| PostgreSQL | 16+ | 主数据库 |
| Redis | 7+ | 缓存 + Celery 消息队列 |
| Python | 3.11+ | 后端运行环境 |
| Node.js | 20+ | 前端构建环境 |
| Nginx | 1.24+ | 反向代理（生产环境） |

---

## 安装与配置

## 1. Docker 安装与配置

本项目支持 Docker Compose 一键部署，建议生产环境使用。

### 1.1 安装 Docker

**Windows (Docker Desktop):**
```bash
# 下载 Docker Desktop Installer
# https://docs.docker.com/desktop/setup/install/windows-install/
# 安装后启动 Docker Desktop，确保右下角托盘图标显示为运行中
```

**Ubuntu / Debian:**
```bash
# 一键安装 Docker
curl -fsSL https://get.docker.com | bash -s docker

# 将当前用户加入 docker 组（避免每次 sudo）
sudo usermod -aG docker $USER
newgrp docker

# 验证安装
docker --version
docker compose version
```

**CentOS / RHEL:**
```bash
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker

# 将当前用户加入 docker 组
sudo usermod -aG docker $USER
newgrp docker
```

### 1.2 Docker 配置说明

项目根目录下的 `docker-compose.yml` 定义了所有服务。关键配置速查：

```yaml
# docker-compose.yml 中的关键端口映射
services:
  postgres:
    ports:
      - "5432:5432"      # 映射宿主机 5432 端口
  redis:
    ports:
      - "6379:6379"      # 映射宿主机 6379 端口
  backend:
    ports:
      - "8000:8000"      # FastAPI 服务
  frontend:
    ports:
      - "3000:80"        # Nginx 静态文件服务
  nginx:
    ports:
      - "80:80"          # 反向代理入口
```

> **端口冲突处理:** 如需修改宿主机端口，编辑 `docker-compose.yml` 中 `ports` 字段的左侧值。例如 `"8080:80"` 表示将容器内 80 端口映射到宿主机 8080 端口。

### 1.3 配置国内镜像加速（中国用户）

创建或编辑 `/etc/docker/daemon.json`:

```json
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
```

然后重启 Docker:
```bash
sudo systemctl restart docker
```

---

## 2. PostgreSQL 安装与配置

### 2.1 使用 Docker 安装（推荐）

```bash
# 启动 PostgreSQL 容器
docker run -d \
  --name ai-judge-postgres \
  -e POSTGRES_USER=ai_judge \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=ai_judge \
  -p 5432:5432 \
  -v postgres_data:/var/lib/postgresql/data \
  postgres:16-alpine
```

### 2.2 裸金属安装

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y postgresql postgresql-client

# 启动服务
sudo systemctl enable --now postgresql

# 切换到 postgres 用户创建数据库
sudo -u postgres psql
```

**CentOS / RHEL:**
```bash
sudo yum install -y postgresql-server postgresql-contrib
sudo postgresql-setup --initdb
sudo systemctl enable --now postgresql
```

### 2.3 创建数据库和用户

```sql
-- 在 psql 中执行（sudo -u postgres psql）
CREATE USER ai_judge WITH PASSWORD 'password';
CREATE DATABASE ai_judge OWNER ai_judge;
GRANT ALL PRIVILEGES ON DATABASE ai_judge TO ai_judge;

-- 验证连接
\c ai_judge ai_judge
\q
```

### 2.4 验证连接

```bash
# 测试连接
psql -h localhost -U ai_judge -d ai_judge -c "SELECT version();"
# 密码提示时输入: password
```

### 2.5 pg_hba.conf 配置（裸金属安装注意）

如果连接时遇到 `password authentication failed` 或 `ident` 认证错误，请修改 `pg_hba.conf`:

```bash
# 找到 pg_hba.conf 位置
sudo find /etc/postgresql -name pg_hba.conf

# 编辑，将以下行中的 peer 或 ident 改为 md5
# local   all   all                    md5
# host    all   all    127.0.0.1/32    md5

# 重启 PostgreSQL
sudo systemctl restart postgresql
```

---

## 3. Redis 安装与配置

### 3.1 使用 Docker 安装（推荐）

```bash
docker run -d \
  --name ai-judge-redis \
  -p 6379:6379 \
  -v redis_data:/data \
  redis:7-alpine \
  redis-server --appendonly yes
```

### 3.2 裸金属安装

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install -y redis-server
sudo systemctl enable --now redis-server
```

**CentOS / RHEL:**
```bash
sudo yum install -y redis
sudo systemctl enable --now redis
```

### 3.3 验证连接

```bash
redis-cli ping
# 应返回: PONG
```

### 3.4 Redis 持久化配置（可选）

编辑 `/etc/redis/redis.conf`:

```conf
# 开启 AOF 持久化
appendonly yes
appendfsync everysec

# 设置密码（推荐生产环境）
requirepass your-redis-password
```

> 如果设置了 Redis 密码，需要在 `.env` 文件中修改 `REDIS_URL`，格式为 `redis://:your-redis-password@localhost:6379/0`。

---

## 4. 环境变量配置 (.env)

这是项目的核心配置文件。从模板复制并编辑:

```bash
cp .env.example .env
```

### 完整配置项说明

```ini
# ============================================
# AI Recruitment Judge - 环境配置
# ============================================

# ---- 应用基础配置 ----
APP_ENV=development
# 可选: development | testing | production
# development: 开启调试日志，CORS 宽松
# production:  关闭调试，禁用 /docs 以外的调试路由

APP_DEBUG=true
# true:  开发模式，显示详细错误信息
# false: 生产模式，隐藏内部错误详情

APP_SECRET_KEY=change-me-to-a-random-secret-key
# !!! 生产环境必须修改 !!!
# 用于 JWT 签名和加密。建议用以下命令生成:
#   python -c "import secrets; print(secrets.token_urlsafe(32))"
# 或:
#   openssl rand -hex 32

# ---- 数据库配置 (PostgreSQL) ----
DATABASE_URL=postgresql+psycopg://ai_judge:password@localhost:5432/ai_judge
# 格式: postgresql+psycopg://用户名:密码@主机:端口/数据库名
# Docker Compose 部署时，主机应写服务名: postgres
# 裸金属部署时，主机写 localhost 或实际 IP

# ---- Redis 配置 ----
REDIS_URL=redis://localhost:6379/0
# 格式: redis://[密码@]主机:端口/数据库编号
# 带密码: redis://:your-password@localhost:6379/0
# Docker Compose 部署时，主机应写服务名: redis

# ---- 文件存储 ----
UPLOAD_DIR=./storage/uploads
# 简历文件上传目录（支持绝对路径或相对路径）

REPORT_DIR=./storage/reports
# 报告存放目录

# ---- AI 服务 (qwenpaw) 配置 ----
QWENPAW_BASE_URL=http://172.16.105.103:8088
# qwenpaw AI 审美官服务的 HTTP 接口地址
# 如果部署在远程服务器，填 http://IP:PORT
# 如果与后端同机部署，填 http://localhost:PORT

QWENPAW_TIMEOUT_SECONDS=300
# AI 分析请求超时时间（秒）。简历/面试分析可能耗时较长

QWENPAW_API_KEY=
# API 密钥（如果有）。留空表示无需认证

# ---- CORS 跨域配置 ----
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
# 允许跨域访问的前端地址列表，用逗号分隔
# 开发环境: http://localhost:5173（Vite 默认端口）
# Docker 生产: http://localhost:3000（Nginx 前端端口）
# 生产环境应替换为实际域名
```

### 生产环境 .env 示例

```ini
APP_ENV=production
APP_DEBUG=false
APP_SECRET_KEY=你的随机密钥
DATABASE_URL=postgresql+psycopg://ai_judge:你的强密码@postgres:5432/ai_judge
REDIS_URL=redis://redis:6379/0
UPLOAD_DIR=/data/uploads
REPORT_DIR=/data/reports
QWENPAW_BASE_URL=http://你的AI服务器IP:8088
QWENPAW_TIMEOUT_SECONDS=300
QWENPAW_API_KEY=
CORS_ORIGINS=https://你的域名.com
```

---

## 5. 后端配置

### 5.1 配置源码位置

后端配置类位于 `backend/app/core/config.py`，使用 `pydantic-settings` 自动从环境变量或 `.env` 文件加载。配置项与 `.env` 一一对应。

```python
# backend/app/core/config.py
class Settings(BaseSettings):
    app_env: str = "development"
    app_debug: bool = True
    app_secret_key: str = "change-me-to-a-random-secret-key"
    database_url: str = "sqlite:///./data.db"     # 默认 SQLite 用于本地快速测试
    redis_url: str = "redis://localhost:6379/0"
    upload_dir: str = "./storage/uploads"
    report_dir: str = "./storage/reports"
    qwenpaw_base_url: str = "http://172.16.105.103:8088"
    qwenpaw_timeout_seconds: int = 300
    qwenpaw_api_key: Optional[str] = None
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
```

> **加载优先级:** 环境变量 > `.env` 文件 > 代码默认值。

### 5.2 Python 虚拟环境

```bash
cd backend

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
source .venv/Scripts/activate
# Linux / macOS:
source .venv/bin/activate

# 升级 pip
pip install --upgrade pip

# 安装项目依赖
pip install -e .

# 验证安装
python -c "from app.core.config import settings; print(settings.app_env)"
```

---

## 6. 前端配置

### 6.1 Vite 代理配置

开发环境的前端代理配置在 `frontend/vite.config.ts`:

```typescript
// frontend/vite.config.ts
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,                        // 前端开发服务器端口
    proxy: {
      '/api': {
        target: 'http://localhost:8000', // 后端 API 地址
        changeOrigin: true,
      },
    },
  },
})
```

> **说明:** 开发时前端通过 Vite 的 proxy 将 `/api` 请求转发到后端，无需配置 Nginx。生产环境由 Nginx 统一反向代理。

### 6.2 安装依赖并启动

```bash
cd frontend

# 安装依赖
npm install

# 开发模式启动（热更新）
npm run dev
# 默认监听 http://localhost:5173

# 生产构建
npm run build
# 构建产物输出到 dist/ 目录，由 Nginx 或 Docker 中的 nginx 容器托管
```

---

## 7. Nginx 配置

### 7.1 配置文件位置

Nginx 配置位于 `deploy/nginx/ai-judge.conf`：

```nginx
server {
    listen 80;
    server_name _;

    # 前端静态文件（Docker Compose 中代理到 frontend 容器）
    location / {
        proxy_pass http://frontend:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 后端 API（Docker Compose 中代理到 backend 容器）
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;   # AI 任务可能耗时较长
        proxy_send_timeout 60s;
    }

    # 健康检查
    location /health {
        proxy_pass http://backend:8000;
    }

    # 文件上传访问
    location /files/ {
        proxy_pass http://backend:8000;
    }
}
```

### 7.2 裸金属部署配置

如果直接部署在物理机（非 Docker），需要修改 `ai-judge.conf` 中的代理地址：

```nginx
# 裸金属部署：将 Docker 服务名替换为 localhost
location / {
    proxy_pass http://localhost:3000;   # 前端 Nginx 端口
}
location /api/ {
    proxy_pass http://localhost:8000;   # FastAPI 后端
}
```

然后将配置复制到 Nginx 配置目录并重载：

```bash
sudo cp deploy/nginx/ai-judge.conf /etc/nginx/conf.d/
sudo nginx -t              # 测试配置是否合法
sudo systemctl reload nginx
```

### 7.3 配置 HTTPS（生产环境）

```bash
# 使用 certbot 获取免费 SSL 证书
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d 你的域名.com

# 或手动配置证书
# 在 ai-judge.conf 中添加:
# listen 443 ssl;
# ssl_certificate /path/to/cert.pem;
# ssl_certificate_key /path/to/key.pem;
```

---

## 8. Celery 异步任务配置

### 8.1 Celery 应用初始化

Celery 任务定义在 `backend/app/workers/` 目录下，自动连接 `.env` 中配置的 `REDIS_URL` 作为消息代理（Broker）。

### 8.2 启动 Worker

```bash
# 激活虚拟环境后
cd backend

# 启动 Celery Worker
celery -A app.workers.celery_app worker --loglevel=info

# 生产环境建议使用 systemd 或 Supervisor 管理
```

### 8.3 主要异步任务

| 任务 | 说明 |
|------|------|
| `analyze_resume` | AI 分析简历 |
| `evaluate_interview` | AI 评价面试记录 |

这些任务会自动从 `REDIS_URL` 指定的 Redis 实例中消费消息。

---

## 9. AI 服务 (qwenpaw) 配置

### 9.1 服务接入说明

qwenpaw AI 审美官是一个独立的 HTTP 服务。本系统通过 HTTP 请求调用该服务进行简历分析和面试评价。

配置项（在 `.env` 中）:

```ini
QWENPAW_BASE_URL=http://172.16.105.103:8088   # qwenpaw 服务地址
QWENPAW_TIMEOUT_SECONDS=300                    # 请求超时时间
QWENPAW_API_KEY=                               # 可选 API Key
```

### 9.2 验证 AI 服务连通性

```bash
# 测试 AI 服务是否可达
curl -X POST http://你的AI服务IP:8088/health

# 或在后端容器中测试
docker exec ai-judge-backend curl -X POST http://172.16.105.103:8088/health
```

### 9.3 qwenpaw Docker 部署参考（如果自行部署）

如果需要自行部署 qwenpaw 服务，可参考:

```bash
# 假设 qwenpaw 以 Docker 方式部署
docker run -d \
  --name qwenpaw-service \
  -p 8088:8088 \
  your-qwenpaw-image:latest
```

---

## 10. Alembic 数据库迁移配置

### 10.1 配置文件

`backend/alembic.ini` 中的关键配置:

```ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+psycopg://ai_judge:password@localhost:5432/ai_judge
```

> **注意:** `alembic.ini` 中的 `sqlalchemy.url` 用于 CLI 运行迁移。Docker 部署时后端容器通过环境变量 `DATABASE_URL` 覆盖此值。

### 10.2 执行迁移

```bash
cd backend
# 确保虚拟环境已激活且 .env 中 DATABASE_URL 正确

# 执行所有待迁移
alembic upgrade head

# 查看迁移历史
alembic history

# 查看当前版本
alembic current

# 创建新迁移（开发时使用）
alembic revision --autogenerate -m "描述修改内容"
```

### 10.3 常见迁移问题

```bash
# 如果提示 "Target database is not up to date"
alembic upgrade head

# 如果提示关系已存在
# 检查数据库中是否已有该表，必要时手动创建初始迁移:
alembic revision --autogenerate -m "initial"
alembic upgrade head

# 如需回滚
alembic downgrade -1   # 回滚一步
alembic downgrade 版本号  # 回滚到指定版本
```

---

## 启动方式

### 方式一：Docker Compose 一键部署（推荐）

适合生产环境和一键部署。

```bash
# 1. 克隆项目并进入目录
cd ai-recruitment-judge

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，将 APP_SECRET_KEY 改为随机字符串
# Docker 模式注意 DATABASE_URL 和 REDIS_URL 中主机名:
#   DATABASE_URL=postgresql+psycopg://ai_judge:password@postgres:5432/ai_judge
#   REDIS_URL=redis://redis:6379/0

# 3. 一键启动所有服务
docker compose up -d

# 查看启动日志
docker compose logs -f

# 检查各服务状态
docker compose ps

# 4. 执行数据库迁移
docker exec -it ai-judge-backend alembic upgrade head

# 5. 访问
# http://localhost （Nginx 入口，同时代理前端和后端 API）
```

**其他 Docker Compose 操作:**

```bash
# 停止所有服务
docker compose down

# 停止并删除数据卷（⚠️ 会清空数据库和 Redis 数据）
docker compose down -v

# 查看实时日志
docker compose logs -f

# 重启特定服务
docker compose restart backend

# 重新构建镜像（修改代码后）
docker compose build backend
docker compose up -d
```

### 方式二：裸金属部署（开发环境）

适合本地开发调试。

**前置条件检查:**

```bash
# 检查 PostgreSQL 是否运行
pg_isready -h localhost -p 5432

# 检查 Redis 是否运行
redis-cli ping

# 检查 Python 版本
python --version   # 需 >= 3.11

# 检查 Node.js 版本
node --version     # 需 >= 20
```

**完整启动步骤:**

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，确保 DATABASE_URL 和 REDIS_URL 使用 localhost

# 2. 初始化数据库
createdb -U ai_judge ai_judge  # 如果没有数据库

# 3. 启动后端
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# 访问 http://localhost:8000/docs 查看 API 文档

# 4. 启动 Celery Worker（新开终端）
cd backend
source .venv/bin/activate
celery -A app.workers.celery_app worker --loglevel=info

# 5. 启动前端（新开终端）
cd frontend
npm install
npm run dev
# 访问 http://localhost:5173
```

### 方式三：systemd 生产部署

适合裸金属生产环境，由 systemd 管理进程生命周期。

**服务文件位置:**

- `deploy/systemd/ai-judge-backend.service` — FastAPI 后端
- `deploy/systemd/ai-judge-worker.service` — Celery Worker

**部署步骤:**

```bash
# 1. 运行初始化脚本
sudo bash deploy/scripts/init-server.sh

# 2. 编辑环境变量
sudo vi /opt/ai-recruitment-judge/.env

# 3. 复制 systemd 服务文件
sudo cp deploy/systemd/ai-judge-backend.service /etc/systemd/system/
sudo cp deploy/systemd/ai-judge-worker.service /etc/systemd/system/
sudo systemctl daemon-reload

# 4. 启动服务
sudo systemctl enable --now ai-judge-backend
sudo systemctl enable --now ai-judge-worker

# 5. 配置 Nginx
sudo cp deploy/nginx/ai-judge.conf /etc/nginx/conf.d/
# ⚠️ 需要编辑 ai-judge.conf，将 proxy_pass 中的服务名改为实际地址
sudo nginx -t
sudo systemctl reload nginx

# 6. 执行数据库迁移
sudo -u ai_judge bash -c "cd /opt/ai-recruitment-judge/backend && alembic upgrade head"

# 查看服务状态
sudo systemctl status ai-judge-backend
sudo systemctl status ai-judge-worker

# 查看日志
sudo journalctl -u ai-judge-backend -f
sudo journalctl -u ai-judge-worker -f
```

**部署脚本（自动化）:**

```bash
# Docker 部署
bash deploy/scripts/deploy.sh docker

# 裸金属部署
bash deploy/scripts/deploy.sh bare
```

---

## 验证部署

启动后访问以下端点确认服务正常运行:

| 服务 | 地址 | 预期结果 |
|------|------|----------|
| 后端健康检查 | `http://localhost:8000/health` | `{"status": "ok"}` |
| API 文档 | `http://localhost:8000/docs` | Swagger UI 页面 |
| 前端页面 | `http://localhost:5173` 或 `http://localhost` | 登录页面 |
| Redis 连接 | `redis-cli ping` | `PONG` |
| 数据库连接 | `psql -U ai_judge -d ai_judge -c "\dt"` | 表列表 |

### 健康检查脚本

创建一个简单的检查脚本:

```bash
#!/bin/bash
echo "=== 服务健康检查 ==="

# 检查后端
curl -s http://localhost:8000/health && echo " - Backend OK" || echo " - Backend FAILED"

# 检查 PostgreSQL
pg_isready -h localhost && echo " - PostgreSQL OK" || echo " - PostgreSQL FAILED"

# 检查 Redis
redis-cli ping | grep -q PONG && echo " - Redis OK" || echo " - Redis FAILED"

# 检查前端
curl -s -o /dev/null -w "%{http_code}" http://localhost:5173 | grep -q 200 && echo " - Frontend OK" || echo " - Frontend FAILED"
```

---

## 常见问题

### Q: 数据库连接失败 "connection refused"
- **原因:** PostgreSQL 未启动、端口错误、或认证配置不正确
- **解决:**
  ```bash
  # 检查 PostgreSQL 是否运行
  systemctl status postgresql
  # 检查端口监听
  ss -tlnp | grep 5432
  # 确认 .env 中 DATABASE_URL 的端口和密码正确
  ```

### Q: Redis 连接失败
- **原因:** Redis 未启动或密码未配置
- **解决:**
  ```bash
  systemctl status redis-server
  redis-cli ping
  # 如果设置了 requirepass，确保 .env 中 REDIS_URL 包含密码
  ```

### Q: Docker Compose 启动后 backend 容器不断重启
- **原因:** 通常是等待 PostgreSQL 和 Redis 就绪的超时
- **解决:**
  ```bash
  docker compose logs postgres  # 查看 PostgreSQL 日志
  docker compose logs backend   # 查看后端错误日志
  # 常见原因: PostgreSQL 数据卷权限问题
  ```

### Q: AI 任务一直处于 "pending" 状态
- **原因:** Celery Worker 未启动或 Redis 连接问题
- **解决:**
  ```bash
  # 确认 Worker 在运行
  docker compose ps | grep worker
  # 或裸金属:
  systemctl status ai-judge-worker
  # 检查 Worker 日志
  docker compose logs worker
  ```

### Q: CORS 错误（前端无法访问后端）
- **原因:** `.env` 中 `CORS_ORIGINS` 未包含前端实际地址
- **解决:** 将前端访问地址添加到 `CORS_ORIGINS`，如 `http://localhost:5173,https://your-domain.com`

### Q: 上传文件失败
- **原因:** `storage/uploads` 目录权限不足
- **解决:**
  ```bash
  mkdir -p storage/uploads storage/reports
  chmod 755 storage/uploads storage/reports
  # Docker 部署检查 volume 挂载
  ```

### Q: 迁移失败 "relation already exists"
- **原因:** 已存在同名表或迁移版本混乱
- **解决:**
  ```bash
  # 尝试 stamp 到最新版本
  alembic stamp head
  alembic upgrade head
  ```

---

## 项目结构

```
ai-recruitment-judge/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── core/            # 配置、安全、日志（config.py 为主要配置类）
│   │   ├── db/              # 数据库会话
│   │   ├── models/          # SQLAlchemy 模型
│   │   ├── schemas/         # Pydantic 模式
│   │   ├── services/        # 业务逻辑
│   │   ├── integrations/qwenpaw/  # AI 服务接入
│   │   ├── workers/         # Celery 异步任务
│   │   └── utils/           # 工具函数
│   ├── alembic/             # 数据库迁移
│   ├── alembic.ini          # 迁移配置
│   ├── Dockerfile           # 后端 Docker 镜像
│   └── pyproject.toml       # Python 项目配置
├── frontend/                 # React 前端
│   ├── src/
│   │   ├── api/             # API 客户端
│   │   ├── app/             # 路由与布局
│   │   ├── components/      # 可复用组件
│   │   ├── pages/           # 页面
│   │   ├── stores/          # 状态管理
│   │   ├── styles/          # 全局样式
│   │   └── types/           # TypeScript 类型
│   ├── Dockerfile           # 前端 Docker 镜像（多阶段构建）
│   └── vite.config.ts       # Vite 构建配置
├── deploy/                   # 部署配置
│   ├── nginx/
│   │   └── ai-judge.conf    # Nginx 反向代理配置
│   ├── systemd/
│   │   ├── ai-judge-backend.service   # 后端 systemd 服务
│   │   └── ai-judge-worker.service    # Worker systemd 服务
│   └── scripts/
│       ├── init-server.sh   # 服务器初始化
│       ├── deploy.sh        # 部署脚本（Docker/裸金属）
│       └── backup-db.sh     # 数据库备份
├── docs/                     # 设计文档
├── storage/                  # 本地存储
│   ├── uploads/             # 简历文件上传
│   ├── reports/             # 报告文件
│   └── logs/                # 日志
├── .env.example              # 环境变量模板
├── docker-compose.yml        # Docker Compose 编排
└── README.md                 # 本文件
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
