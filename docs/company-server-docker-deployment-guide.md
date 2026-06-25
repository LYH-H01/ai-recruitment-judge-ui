# 公司服务器 Docker 部署指南

本文档面向将 `ai-recruitment-judge` 部署到公司 Linux 服务器的生产或准生产环境。部署方式以 Docker Compose 为主，包含前端、后端、Celery Worker、PostgreSQL、Redis、Nginx，以及 qwenpaw AI 服务接入。

> 当前仓库的 `docker-compose.yml` 可以直接启动完整服务栈，但生产部署前请务必修改数据库密码、应用密钥、CORS、qwenpaw 地址，并确认数据库表已初始化。

## 1. 部署架构

服务访问链路：

```text
用户浏览器
  -> 公司域名/IP:80 或 443
  -> nginx 容器
  -> frontend 容器，提供 React 静态页面
  -> backend 容器，提供 FastAPI 接口
  -> postgres 容器，存储业务数据
  -> redis 容器，作为 Celery 队列和缓存
  -> worker 容器，执行简历分析、面试评估等异步 AI 任务
  -> qwenpaw AI 服务，外部 HTTP 服务
```

当前 Compose 服务：

| 服务 | 容器名 | 作用 | 默认端口 |
| --- | --- | --- | --- |
| `nginx` | `ai-judge-nginx` | 统一入口、反向代理 | 宿主机 `80` -> 容器 `80` |
| `frontend` | `ai-judge-frontend` | React 静态页面 | 宿主机 `3000` -> 容器 `80` |
| `backend` | `ai-judge-backend` | FastAPI 后端 | 宿主机 `8000` -> 容器 `8000` |
| `worker` | `ai-judge-worker` | Celery 异步任务 | 无公开端口 |
| `postgres` | `ai-judge-postgres` | PostgreSQL 数据库 | 宿主机 `5432` -> 容器 `5432` |
| `redis` | `ai-judge-redis` | Redis 队列/缓存 | 宿主机 `6379` -> 容器 `6379` |

生产环境建议只对公司内网或公网开放 `80/443`，`5432`、`6379`、`8000`、`3000` 不需要对外开放。

## 2. 服务器准备

推荐配置：

| 项目 | 建议 |
| --- | --- |
| 操作系统 | Ubuntu 22.04/24.04、Debian 12、CentOS/Rocky 9 |
| CPU | 2 核以上 |
| 内存 | 4 GB 以上，AI 任务并发较高时建议 8 GB+ |
| 磁盘 | 50 GB 以上，上传文件和报告较多时单独挂载数据盘 |
| Docker | Docker Engine 24+ |
| Compose | Docker Compose v2 |

安装 Docker 和 Compose：

```bash
curl -fsSL https://get.docker.com | sudo bash
sudo systemctl enable --now docker
docker --version
docker compose version
```

如果希望非 root 用户执行 Docker：

```bash
sudo usermod -aG docker $USER
newgrp docker
```

创建部署目录：

```bash
sudo mkdir -p /opt/ai-recruitment-judge
sudo chown -R $USER:$USER /opt/ai-recruitment-judge
```

## 3. 获取代码

方式一：服务器可访问 Git 仓库。

```bash
cd /opt
git clone <你的仓库地址> ai-recruitment-judge
cd /opt/ai-recruitment-judge
```

方式二：服务器不能访问 Git，使用离线包上传。

```bash
# 在开发机打包，建议排除 node_modules、.git、临时文件
tar --exclude=node_modules --exclude=.git --exclude=frontend/dist -czf ai-recruitment-judge.tar.gz ai-recruitment-judge

# 上传到服务器后
sudo mkdir -p /opt/ai-recruitment-judge
sudo tar -xzf ai-recruitment-judge.tar.gz -C /opt/ai-recruitment-judge --strip-components=1
cd /opt/ai-recruitment-judge
```

## 4. 生产配置

复制环境变量模板：

```bash
cd /opt/ai-recruitment-judge
cp .env.example .env
```

编辑 `.env`：

```bash
vi .env
```

推荐生产配置示例：

```ini
APP_ENV=production
APP_DEBUG=false
APP_SECRET_KEY=请替换为随机强密钥

DATABASE_URL=postgresql+psycopg://ai_judge:请替换为强数据库密码@postgres:5432/ai_judge
REDIS_URL=redis://redis:6379/0

UPLOAD_DIR=/data/uploads
REPORT_DIR=/data/reports

QWENPAW_BASE_URL=http://你的-qwenpaw-服务地址:8088
QWENPAW_TIMEOUT_SECONDS=300
QWENPAW_API_KEY=

CORS_ORIGINS=http://你的服务器IP,https://你的域名
```

生成 `APP_SECRET_KEY`：

```bash
openssl rand -hex 32
```

### 4.1 必须同步修改 Compose 中的数据库密码

当前 `docker-compose.yml` 里 PostgreSQL 密码和后端连接串默认写死为 `password`。生产环境请将以下位置改成同一个强密码：

```yaml
services:
  postgres:
    environment:
      POSTGRES_PASSWORD: 请替换为强数据库密码

  backend:
    environment:
      DATABASE_URL: postgresql+psycopg://ai_judge:请替换为强数据库密码@postgres:5432/ai_judge

  worker:
    environment:
      DATABASE_URL: postgresql+psycopg://ai_judge:请替换为强数据库密码@postgres:5432/ai_judge
```

也可以将 `docker-compose.yml` 改为读取 `.env` 变量，例如：

```yaml
POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
DATABASE_URL: ${DATABASE_URL}
```

然后在 `.env` 中增加：

```ini
POSTGRES_PASSWORD=请替换为强数据库密码
```

## 5. 启动服务

首次构建并启动：

```bash
cd /opt/ai-recruitment-judge
docker compose up -d --build
```

查看容器状态：

```bash
docker compose ps
```

查看日志：

```bash
docker compose logs -f
docker compose logs -f backend
docker compose logs -f worker
docker compose logs -f nginx
```

确认健康检查：

```bash
curl http://127.0.0.1/health
curl http://127.0.0.1/api/v1/auth/login
```

`/health` 正常时会返回类似：

```json
{"status":"ok","service":"ai-recruitment-judge"}
```

## 6. 数据库初始化

后端在 `APP_ENV=development` 时会自动建表，但生产环境不会自动建表。当前仓库 `backend/alembic/versions` 目录为空，因此首次生产部署建议使用 `deploy/sql` 下的 SQL 初始化数据库。

### 6.1 新 Docker 卷首次部署

如果使用 Compose 内置 PostgreSQL，`POSTGRES_USER`、`POSTGRES_PASSWORD`、`POSTGRES_DB` 会在数据库卷第一次创建时自动创建角色和数据库。启动后执行建表 SQL：

```bash
cd /opt/ai-recruitment-judge
docker compose exec -T postgres psql -U ai_judge -d ai_judge < deploy/sql/02_init_ai_judge_schema.sql
```

如果需要导入仓库提供的初始用户和权限数据：

```bash
docker compose exec -T postgres psql -U ai_judge -d ai_judge < deploy/sql/03_sync_users_permissions_from_sqlite.sql
```

注意：`03_sync_users_permissions_from_sqlite.sql` 中包含初始化用户和密码哈希，且部分中文在当前文件中可能存在编码显示问题。生产环境建议导入后立即在系统内修改默认账号密码，或由后端提供脚本重新创建管理员账号。

### 6.2 已有 PostgreSQL 或外部数据库

如果公司已有 PostgreSQL，不使用 Compose 的 `postgres` 容器：

1. 将 `docker-compose.yml` 中的 `postgres` 服务去掉或不启动。
2. 将 `DATABASE_URL` 改为外部数据库地址，例如：

```ini
DATABASE_URL=postgresql+psycopg://ai_judge:强密码@10.0.0.12:5432/ai_judge
```

3. 在外部数据库执行：

```bash
psql -h 10.0.0.12 -U postgres -d postgres -f deploy/sql/01_create_ai_judge_database.sql
psql -h 10.0.0.12 -U ai_judge -d ai_judge -f deploy/sql/02_init_ai_judge_schema.sql
```

如果数据库没有安装 `vector` 扩展，`02_init_ai_judge_schema.sql` 的 `CREATE EXTENSION IF NOT EXISTS vector;` 可能失败。当前业务表没有 vector 字段时，可以先确认是否需要该扩展；如暂不需要，可在执行前删除或注释该行。

### 6.3 验证表结构

```bash
docker compose exec postgres psql -U ai_judge -d ai_judge -c "\dt"
docker compose exec postgres psql -U ai_judge -d ai_judge -c "select id, username, role from users order by id;"
```

## 7. Nginx、域名和 HTTPS

仓库提供了 `deploy/nginx/ai-judge.conf`，Compose 中的 `nginx` 服务会挂载它作为默认站点。

默认入口：

```text
http://服务器IP/
```

如果已有域名，例如 `hr.example.com`，建议将 DNS A 记录指向服务器 IP，并将 `CORS_ORIGINS` 改为：

```ini
CORS_ORIGINS=https://hr.example.com
```

### 7.1 使用公司网关或外部 Nginx 做 HTTPS

推荐公司服务器只运行本项目 Compose，HTTPS 由公司统一网关、负载均衡或宿主机 Nginx 处理：

```nginx
server {
    listen 443 ssl;
    server_name hr.example.com;

    ssl_certificate /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 300s;
    }
}
```

如果宿主机已有 Nginx 占用 80 端口，可以把 Compose 中 `nginx` 的端口改为：

```yaml
ports:
  - "8080:80"
```

然后宿主机 Nginx 反代到 `http://127.0.0.1:8080`。

## 8. qwenpaw AI 服务连通

后端和 worker 都会读取：

```ini
QWENPAW_BASE_URL=http://你的-qwenpaw-服务地址:8088
QWENPAW_TIMEOUT_SECONDS=300
QWENPAW_API_KEY=
```

在服务器上先测试网络：

```bash
curl -I http://你的-qwenpaw-服务地址:8088
```

在后端容器里测试：

```bash
docker compose exec backend python - <<'PY'
import httpx, os
base = os.getenv("QWENPAW_BASE_URL")
print("QWENPAW_BASE_URL =", base)
try:
    r = httpx.get(base, timeout=10)
    print(r.status_code)
    print(r.text[:200])
except Exception as exc:
    print(type(exc).__name__, exc)
PY
```

如果 qwenpaw 只能在公司内网访问，请确认 Docker 容器所在服务器也能访问该内网地址，并检查防火墙、安全组、路由策略。

## 9. 常用运维命令

查看服务：

```bash
docker compose ps
```

查看日志：

```bash
docker compose logs -f backend
docker compose logs -f worker
docker compose logs -f postgres
docker compose logs -f redis
docker compose logs -f nginx
```

重启单个服务：

```bash
docker compose restart backend
docker compose restart worker
```

停止服务：

```bash
docker compose down
```

停止并删除数据库、Redis、文件存储卷：

```bash
docker compose down -v
```

> `down -v` 会删除 Docker volume，数据库、Redis 数据、上传文件都会丢失。生产环境除非确认已有备份，否则不要执行。

进入容器：

```bash
docker compose exec backend bash
docker compose exec postgres psql -U ai_judge -d ai_judge
docker compose exec redis redis-cli
```

## 10. 版本更新流程

推荐发布步骤：

```bash
cd /opt/ai-recruitment-judge

# 1. 备份数据库
docker compose exec -T postgres pg_dump -U ai_judge -d ai_judge -F c > backups/ai_judge_$(date +%Y%m%d_%H%M%S).dump

# 2. 拉取或上传新代码
git pull

# 3. 重新构建镜像
docker compose build backend worker frontend

# 4. 启动新版本
docker compose up -d

# 5. 检查日志和健康状态
docker compose ps
docker compose logs --tail=100 backend
curl http://127.0.0.1/health
```

如果未来补齐 Alembic 迁移脚本，更新后再执行：

```bash
docker compose exec backend alembic upgrade head
```

当前仓库未看到可执行的 Alembic 版本脚本，生产库结构变更时请优先提供明确 SQL 迁移脚本，并在备份后执行。

## 11. 备份与恢复

创建备份目录：

```bash
mkdir -p /opt/ai-recruitment-judge/backups
```

数据库备份：

```bash
cd /opt/ai-recruitment-judge
docker compose exec -T postgres pg_dump -U ai_judge -d ai_judge -F c > backups/ai_judge_$(date +%Y%m%d_%H%M%S).dump
```

数据库恢复：

```bash
cd /opt/ai-recruitment-judge
docker compose exec -T postgres pg_restore -U ai_judge -d ai_judge --clean --if-exists < backups/你的备份文件.dump
```

上传文件和报告使用 Docker volume `storage_data`，建议定期备份：

```bash
docker run --rm \
  -v ai-recruitment-judge_storage_data:/data \
  -v /opt/ai-recruitment-judge/backups:/backup \
  alpine tar -czf /backup/storage_$(date +%Y%m%d_%H%M%S).tar.gz -C /data .
```

如果实际 volume 名称不同，使用以下命令查看：

```bash
docker volume ls | grep storage
```

## 12. 安全加固建议

1. 修改 `POSTGRES_PASSWORD`，不要使用默认 `password` 或 `123456`。
2. 修改 `APP_SECRET_KEY`，不要使用 `.env.example` 默认值。
3. 防火墙只开放 `80/443`，不要对公网开放 `5432/6379/8000/3000`。
4. 导入默认用户后立即修改管理员密码。
5. 生产环境设置 `APP_ENV=production`、`APP_DEBUG=false`。
6. `CORS_ORIGINS` 只保留正式域名，不要保留不需要的 localhost。
7. 上传文件和数据库要定期备份，并验证恢复流程。
8. 如果服务器公网可访问，建议使用 HTTPS，并由公司网关或宿主机 Nginx 统一处理证书。

Ubuntu UFW 示例：

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

## 13. 常见问题

### 13.1 backend 容器反复重启

查看日志：

```bash
docker compose logs -f backend
```

常见原因：

- `DATABASE_URL` 密码与 PostgreSQL 容器密码不一致。
- PostgreSQL 数据卷已经初始化过，后来改了 `POSTGRES_PASSWORD`，旧卷不会自动改密码。
- 生产环境未初始化表结构。
- qwenpaw 地址不可达导致 AI 任务失败，但一般不会导致 backend 启动失败。

如果是测试环境且可以清空数据，可执行：

```bash
docker compose down -v
docker compose up -d --build
```

生产环境不要用 `down -v`。

### 13.2 前端可以打开，但登录或接口请求失败

检查：

```bash
curl http://127.0.0.1/health
docker compose logs --tail=100 backend
docker compose logs --tail=100 nginx
```

确认：

- `backend` 容器正常运行。
- `deploy/nginx/ai-judge.conf` 中 `/api/` 反代到 `http://backend:8000`。
- `CORS_ORIGINS` 包含实际访问域名。

### 13.3 AI 任务一直 pending

检查 worker：

```bash
docker compose ps worker
docker compose logs -f worker
docker compose exec redis redis-cli ping
```

确认：

- `worker` 正常运行。
- `REDIS_URL=redis://redis:6379/0`。
- worker 和 backend 使用同一个 Redis。
- qwenpaw 服务可访问。

### 13.4 文件上传失败

检查 storage volume 和后端日志：

```bash
docker compose logs -f backend
docker volume ls | grep storage
```

确认 Compose 中 backend 和 worker 都挂载了：

```yaml
volumes:
  - storage_data:/data
```

并且环境变量为：

```ini
UPLOAD_DIR=/data/uploads
REPORT_DIR=/data/reports
```

### 13.5 修改密码后数据库仍然认证失败

PostgreSQL 官方镜像只在数据卷第一次创建时读取 `POSTGRES_PASSWORD`。如果数据卷已存在，修改 Compose 不会自动修改数据库用户密码。

进入数据库手动修改：

```bash
docker compose exec postgres psql -U ai_judge -d ai_judge
```

执行：

```sql
ALTER USER ai_judge WITH PASSWORD '新的强密码';
```

然后同步更新 backend、worker 的 `DATABASE_URL` 并重启：

```bash
docker compose up -d
docker compose restart backend worker
```

## 14. 部署验收清单

上线前逐项确认：

- [ ] `docker compose ps` 所有服务为 `Up`。
- [ ] `curl http://127.0.0.1/health` 返回正常。
- [ ] 浏览器可访问 `http://服务器IP/` 或正式域名。
- [ ] 可以登录系统。
- [ ] 可以创建候选人。
- [ ] 可以上传简历文件。
- [ ] 简历 AI 分析任务可以完成。
- [ ] 面试 AI 评估任务可以完成。
- [ ] `worker` 日志无持续异常。
- [ ] `backend` 日志无持续异常。
- [ ] 数据库备份命令可执行。
- [ ] 防火墙只开放必要端口。
- [ ] 默认账号密码已修改。

