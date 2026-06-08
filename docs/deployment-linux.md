# Linux 部署方案

## 推荐架构

```text
Nginx (80/443)
  ├── / → frontend (React 静态文件)
  └── /api/ → backend (FastAPI :8000)

Backend (:8000)
  ├── PostgreSQL (:5432)
  ├── Redis (:6379)
  └── qwenpaw (:8088)

Worker (Celery)
  ├── Redis (任务队列)
  └── qwenpaw (HTTP 调用)
```

## 方案一：Docker Compose（推荐）

### 前置条件

- Docker 24+
- Docker Compose v2+

### 部署步骤

```bash
# 1. 克隆项目
git clone <repo-url> /opt/ai-recruitment-judge
cd /opt/ai-recruitment-judge

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，修改数据库密码和 AI 服务地址

# 3. 启动所有服务
docker-compose up -d

# 4. 初始化数据库
docker-compose exec backend alembic upgrade head

# 5. 检查服务状态
docker-compose ps
```

### 服务端口

| 服务 | 端口 | 说明 |
|------|------|------|
| Nginx | 80 | 反向代理 |
| Backend | 8000 | FastAPI 服务 |
| Frontend | 3000 | 静态文件服务 |
| PostgreSQL | 5432 | 数据库 |
| Redis | 6379 | 缓存/队列 |

## 方案二：裸金属部署

### 前置条件

```bash
# Ubuntu/Debian
apt-get update
apt-get install -y python3 python3-pip python3-venv postgresql redis-server nginx

# 创建用户
useradd -r -s /bin/false -d /opt/ai-recruitment-judge ai_judge
```

### 后端部署

```bash
cd /opt/ai-recruitment-judge/backend

# Python 虚拟环境
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# 数据库迁移
alembic upgrade head

# 配置 systemd 服务
cp ../deploy/systemd/ai-judge-backend.service /etc/systemd/system/
cp ../deploy/systemd/ai-judge-worker.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable ai-judge-backend ai-judge-worker
systemctl start ai-judge-backend ai-judge-worker
```

### 前端部署

```bash
cd /opt/ai-recruitment-judge/frontend
npm install
npm run build

# 配置 Nginx
cp ../deploy/nginx/ai-judge.conf /etc/nginx/conf.d/
nginx -t && systemctl reload nginx
```

## 数据库备份

```bash
# 手动备份
pg_dump -U ai_judge -d ai_judge -F c -f backup_$(date +%Y%m%d).sql

# 或使用备份脚本
bash deploy/scripts/backup-db.sh
```

建议配置 crontab 定时备份：

```cron
0 2 * * * /opt/ai-recruitment-judge/deploy/scripts/backup-db.sh
```
