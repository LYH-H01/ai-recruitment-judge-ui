# AI招聘审美官档案系统项目搭建方案

本文档用于规划一个独立的 Web 档案系统，用于承接现有 qwenpaw AI审美官的简历筛选、初试/复试/终试评价结果，并为后续试用期评价、答辩、转正盘点、季度盘点等场景预留扩展能力。

当前已知条件：

- qwenpaw 已部署在公司 Linux 服务器上。
- qwenpaw 启动命令：

```bash
nohup uvicorn qwenpaw.app._app:app --host 0.0.0.0 --port 8088 > qwenpaw.log 2>&1 &
```

- 在连接公司 VPN 的情况下，可以通过 HTTP 访问 qwenpaw 服务。
- 新系统采用 `FastAPI + PostgreSQL + Redis + AI Worker + Web 前端`。
- qwenpaw 不直接作为业务后端，而作为 AI 分析服务接入。

---

## 1. 总体定位

本项目的核心不是重新制作 AI 审美官，而是将已有 qwenpaw 智能体工程化接入到一个可管理、可追溯、可扩展的候选人档案系统中。

推荐职责边界：

```text
qwenpaw AI审美官
  负责：简历筛选、面试评价、对话修正、报告生成

FastAPI 档案系统后端
  负责：候选人管理、任务调度、结果入库、版本管理、状态流转、权限、审计

PostgreSQL
  负责：结构化候选人档案、评价结果、版本记录、状态记录

文件存储
  负责：简历原文、附件、面试文本、报告文件

Web 前端
  负责：HR 查看、上传、筛选、修正、确认入档、状态管理
```

总体调用链：

```text
HR Web界面
  ↓
FastAPI 业务后端
  ↓
AI Task 任务队列
  ↓
AI Worker
  ↓ HTTP
qwenpaw 服务：http://<公司服务器IP或域名>:8088
  ↓
返回 AI 分析结果
  ↓
结果解析与标准化
  ↓
PostgreSQL 入库
  ↓
Web 页面展示
```

---

## 2. 项目文件夹架构

推荐使用前后端分离、Worker 独立、部署配置独立的结构。

```text
ai-recruitment-judge/
├── README.md
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── ai-judge-web-architecture.md
│   ├── api-design.md
│   ├── database-design.md
│   ├── deployment-linux.md
│   └── qwenpaw-integration.md
│
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── logging.py
│   │   │   └── exceptions.py
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   └── base.py
│   │   ├── models/
│   │   │   ├── user.py
│   │   │   ├── candidate.py
│   │   │   ├── resume.py
│   │   │   ├── interview.py
│   │   │   ├── evaluation_version.py
│   │   │   ├── revision.py
│   │   │   ├── ai_task.py
│   │   │   ├── file_asset.py
│   │   │   └── audit_log.py
│   │   ├── schemas/
│   │   │   ├── candidate.py
│   │   │   ├── resume.py
│   │   │   ├── interview.py
│   │   │   ├── evaluation.py
│   │   │   ├── revision.py
│   │   │   └── ai_task.py
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── v1/
│   │   │       ├── candidates.py
│   │   │       ├── resumes.py
│   │   │       ├── interviews.py
│   │   │       ├── revisions.py
│   │   │       ├── ai_tasks.py
│   │   │       ├── files.py
│   │   │       └── auth.py
│   │   ├── services/
│   │   │   ├── candidate_service.py
│   │   │   ├── resume_service.py
│   │   │   ├── interview_service.py
│   │   │   ├── evaluation_service.py
│   │   │   ├── revision_service.py
│   │   │   ├── ai_task_service.py
│   │   │   ├── file_service.py
│   │   │   └── audit_service.py
│   │   ├── integrations/
│   │   │   └── qwenpaw/
│   │   │       ├── client.py
│   │   │       ├── payload_builder.py
│   │   │       ├── result_parser.py
│   │   │       ├── output_schema.py
│   │   │       └── exceptions.py
│   │   ├── workers/
│   │   │   ├── celery_app.py
│   │   │   └── ai_tasks.py
│   │   └── utils/
│   │       ├── text_extract.py
│   │       ├── json_safe.py
│   │       └── time.py
│   └── tests/
│       ├── test_qwenpaw_parser.py
│       ├── test_resume_flow.py
│       └── test_interview_flow.py
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── app/
│       │   ├── router.tsx
│       │   └── layout.tsx
│       ├── api/
│       │   ├── client.ts
│       │   ├── candidates.ts
│       │   ├── resumes.ts
│       │   ├── interviews.ts
│       │   ├── revisions.ts
│       │   └── aiTasks.ts
│       ├── pages/
│       │   ├── CandidateList.tsx
│       │   ├── CandidateDetail.tsx
│       │   ├── ResumeAnalyze.tsx
│       │   ├── InterviewEvaluate.tsx
│       │   ├── RevisionSession.tsx
│       │   └── Settings.tsx
│       ├── components/
│       │   ├── CandidateStatusTag.tsx
│       │   ├── EvaluationVersionList.tsx
│       │   ├── ScoreTable.tsx
│       │   ├── MarkdownReport.tsx
│       │   └── TaskStatus.tsx
│       └── types/
│           ├── candidate.ts
│           ├── resume.ts
│           ├── interview.ts
│           └── evaluation.ts
│
├── deploy/
│   ├── nginx/
│   │   └── ai-judge.conf
│   ├── systemd/
│   │   ├── ai-judge-backend.service
│   │   └── ai-judge-worker.service
│   └── scripts/
│       ├── init-server.sh
│       ├── backup-db.sh
│       └── deploy.sh
│
└── storage/
    ├── uploads/
    ├── reports/
    └── logs/
```

说明：

- `backend/app/integrations/qwenpaw/` 是 qwenpaw 接入的核心目录。
- `backend/app/workers/` 负责异步执行简历筛选、面试评价、对话修正等耗时任务。
- `frontend/` 是 HR 使用的独立 Web 管理界面。
- `docs/` 存放接口、数据库、部署、qwenpaw 对接等设计文档。
- `storage/` 仅用于本地开发或单机部署。生产环境可替换为 MinIO 或其他对象存储。

---

## 3. 后端模块实现方式

### 3.1 FastAPI 入口

`backend/app/main.py`：

```python
from fastapi import FastAPI
from app.api.router import api_router

app = FastAPI(title="AI招聘审美官档案系统")
app.include_router(api_router, prefix="/api")
```

后端主要提供：

- 候选人 CRUD
- 简历上传与分析任务创建
- 面试文本上传与评价任务创建
- AI 任务状态查询
- 评价版本管理
- 对话式修正
- 文件访问
- 用户权限与审计

### 3.2 配置管理

`backend/app/core/config.py` 从 `.env` 读取配置：

```env
APP_ENV=production
DATABASE_URL=postgresql+psycopg://ai_judge:password@postgres:5432/ai_judge
REDIS_URL=redis://redis:6379/0
UPLOAD_DIR=/data/uploads
REPORT_DIR=/data/reports

QWENPAW_BASE_URL=http://172.16.105.103:8088
QWENPAW_TIMEOUT_SECONDS=300
QWENPAW_API_KEY=
```

如果新系统与 qwenpaw 部署在同一台 Linux 服务器上，优先使用：

```env
QWENPAW_BASE_URL=http://172.16.105.103:8088
```

如果新系统和 qwenpaw 不在同一台服务器，但都在 VPN 内网中，则使用：

```env
QWENPAW_BASE_URL=http://<公司内网IP>:8088
```

---

## 4. qwenpaw 接入实现方式

### 4.1 接入原则

前端不直接访问 qwenpaw。所有 AI 调用都经过档案系统后端。

原因：

- 需要统一权限控制。
- 需要把输入、输出、错误、耗时全部记录到 `ai_tasks`。
- 需要把 AI 输出解析成统一 JSON。
- 需要保存评价版本，避免覆盖历史。
- 需要支持失败重试。

推荐调用关系：

```text
frontend
  ↓
backend API
  ↓
ai_tasks 表创建任务
  ↓
Redis / Celery
  ↓
AI Worker
  ↓
qwenpaw HTTP API
```

### 4.2 qwenpaw Client

`backend/app/integrations/qwenpaw/client.py`：

```python
import httpx


class QwenpawClient:
    def __init__(self, base_url: str, timeout_seconds: int = 300, api_key: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key

    async def run(self, endpoint: str, payload: dict) -> dict:
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                f"{self.base_url}{endpoint}",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()
```

注意：这里的 `endpoint` 目前需要用户提供，例如 `/run`、`/chat`、`/agent/run` 或其他实际接口。

### 4.3 Payload Builder

`payload_builder.py` 负责把业务数据转成 qwenpaw 请求体。

简历筛选输入：

```python
def build_resume_screening_payload(
    position_type: str,
    candidate: dict,
    resume_text: str,
) -> dict:
    return {
        "agent": position_type,
        "task_type": "resume_screening",
        "candidate": candidate,
        "input": {
            "resume_text": resume_text,
        },
        "output_format": "json",
    }
```

面试评价输入：

```python
def build_interview_evaluation_payload(
    position_type: str,
    round_type: str,
    candidate: dict,
    resume_report: str,
    interview_transcript: str,
) -> dict:
    return {
        "agent": position_type,
        "task_type": "interview_evaluation",
        "round_type": round_type,
        "candidate": candidate,
        "input": {
            "resume_report": resume_report,
            "interview_transcript": interview_transcript,
        },
        "output_format": "json",
    }
```

对话修正输入：

```python
def build_revision_payload(
    position_type: str,
    target_type: str,
    original_report: str,
    original_result_json: dict,
    user_feedback: str,
    history_messages: list[dict],
) -> dict:
    return {
        "agent": position_type,
        "task_type": "revision",
        "target_type": target_type,
        "input": {
            "original_report": original_report,
            "original_result_json": original_result_json,
            "user_feedback": user_feedback,
            "history_messages": history_messages,
        },
        "output_format": "json",
    }
```

以上是推荐格式。实际最终格式要根据 qwenpaw 的真实接口调整。

### 4.4 Result Parser

`result_parser.py` 负责把 qwenpaw 返回结果标准化。

目标标准结构：

```json
{
  "task_type": "resume_screening",
  "position_type": "sales",
  "candidate_name": "张三",
  "classification": "灰清单",
  "recommendation": "待定",
  "total_score": 72,
  "scores": {
    "兴趣": 16,
    "狼性": 18,
    "情商": 15,
    "搞成铁杆": 13,
    "AI能力": 10
  },
  "highlights": [],
  "risk_points": [],
  "report_markdown": "## 简历分析报告..."
}
```

如果 qwenpaw 能直接返回 JSON，则 parser 只做校验和字段归一化。

如果 qwenpaw 返回 Markdown，则 parser 需要：

- 提取黑/灰/白清单结论。
- 提取综合评分。
- 提取各维度分数。
- 提取亮点。
- 提取风险点。
- 保留完整 Markdown 报告。

长期建议让 qwenpaw 明确输出固定 JSON，减少解析不稳定性。

---

## 5. AI 任务执行流程

### 5.1 简历筛选流程

```text
1. HR 创建候选人
2. HR 上传简历
3. 后端解析简历文本
4. HR 点击“开始简历筛选”
5. 后端创建 ai_task，状态 pending
6. Worker 获取任务，状态 running
7. Worker 调用 qwenpaw
8. Worker 解析 qwenpaw 输出
9. 写入 resumes
10. 写入 evaluation_versions
11. 更新 candidates.status = resume_screened
12. ai_task 状态 success
```

### 5.2 面试评价流程

```text
1. HR 上传或粘贴面试文本
2. 选择轮次：初试 / 复试 / 终试
3. 后端读取候选人最新简历分析结果
4. 后端创建 ai_task，状态 pending
5. Worker 调用 qwenpaw 对应岗位 IID 能力
6. Worker 解析输出
7. 写入 interviews
8. 写入 evaluation_versions
9. 更新候选人当前状态
10. ai_task 状态 success
```

### 5.3 对话式修正流程

```text
1. HR 打开某份简历报告或某轮面试报告
2. HR 输入修正意见
3. 后端创建 revision_session
4. 后端创建 revision_message
5. Worker 调用 qwenpaw revision 任务
6. qwenpaw 返回修正版结果
7. 系统暂存为 revision draft
8. HR 点击“确认入档”
9. 写入 evaluation_versions 新版本
10. 原始 AI 版本不覆盖，保留历史
```

关键规则：

- AI 修正结果不能自动覆盖正式评价。
- 必须由 HR 点击确认后，才能成为新的正式版本。
- 所有版本必须保留输入快照、输出结果、修改原因。

---

## 6. 数据库核心设计

### 6.1 candidates

候选人主表。

```text
id
name
phone
email
gender
age
city
current_company
target_position
position_type: sales / delivery / development
source
status
created_at
updated_at
```

### 6.2 resumes

简历表。

```text
id
candidate_id
file_asset_id
raw_text
position_type
classification
recommendation
total_score
ai_result_json
ai_report_markdown
skill_name
model_version
created_at
updated_at
```

### 6.3 interviews

面试评价表。

```text
id
candidate_id
round_type: first / second / final
round_name: 初试 / 复试 / 终试
interviewer
interview_time
transcript_text
transcript_jsonl
recommendation
total_score
ai_result_json
ai_report_markdown
status
created_at
updated_at
```

### 6.4 evaluation_versions

评价版本表。

```text
id
candidate_id
target_type: resume / interview / probation / defense / conversion / quarterly_review
target_id
version_no
source: ai / human / ai_after_revision
input_snapshot_json
result_json
report_markdown
change_reason
created_by
created_at
```

### 6.5 ai_tasks

AI 任务表。

```text
id
task_type: resume_screening / interview_evaluation / revision
candidate_id
target_type
target_id
position_type
round_type
status: pending / running / success / failed / canceled
request_payload_json
response_payload_json
normalized_result_json
error_message
started_at
finished_at
created_at
updated_at
```

### 6.6 revision_sessions

对话修正会话表。

```text
id
candidate_id
target_type
target_id
status: active / applied / canceled
created_by
created_at
updated_at
```

### 6.7 revision_messages

对话修正消息表。

```text
id
session_id
role: user / assistant / system
content
created_at
```

### 6.8 file_assets

文件资产表。

```text
id
candidate_id
file_type: resume / interview_transcript / attachment / report
original_name
storage_path
mime_type
size
sha256
created_at
```

### 6.9 audit_logs

审计日志表。

```text
id
user_id
action
target_type
target_id
before_json
after_json
created_at
```

---

## 7. 前端页面设计

推荐使用：

```text
React + Vite + TypeScript + Ant Design
```

也可以使用：

```text
Vue 3 + Vite + TypeScript + Element Plus
```

### 7.1 候选人列表页

功能：

- 按岗位类型筛选：销售 / 交付 / 研发
- 按候选人状态筛选
- 按黑白灰结论筛选
- 按综合评分排序
- 搜索姓名、手机号、公司

展示字段：

```text
姓名
手机号
岗位类型
当前状态
简历结论
最近面试结论
综合评分
更新时间
操作
```

### 7.2 候选人详情页

Tab 设计：

```text
基础信息
简历档案
初试评价
复试评价
终试评价
修正记录
状态流转
附件
```

### 7.3 简历分析页

功能：

- 上传简历
- 展示简历原文
- 触发 AI 简历筛选
- 展示黑/灰/白结论
- 展示评分、亮点、风险点
- 展示 Markdown 报告
- 重新分析
- 查看历史版本

### 7.4 面试评价页

功能：

- 上传或粘贴面试文本
- 选择初试/复试/终试
- 触发 AI 面试评价
- 展示评分维度
- 展示推荐结论
- 查看历史版本
- 发起对话修正

### 7.5 对话修正页

推荐布局：

```text
左侧：对话输入与消息历史
右侧：当前评价报告
底部：保存为新版本 / 放弃 / 对比历史版本
```

---

## 8. API 设计

### 8.1 候选人

```http
POST /api/v1/candidates
GET /api/v1/candidates
GET /api/v1/candidates/{candidate_id}
PATCH /api/v1/candidates/{candidate_id}
GET /api/v1/candidates/{candidate_id}/timeline
```

### 8.2 简历

```http
POST /api/v1/candidates/{candidate_id}/resumes/upload
POST /api/v1/resumes/{resume_id}/analyze
GET /api/v1/resumes/{resume_id}
GET /api/v1/resumes/{resume_id}/versions
```

### 8.3 面试

```http
POST /api/v1/candidates/{candidate_id}/interviews
POST /api/v1/interviews/{interview_id}/evaluate
GET /api/v1/interviews/{interview_id}
GET /api/v1/interviews/{interview_id}/versions
```

### 8.4 修正

```http
POST /api/v1/revisions
POST /api/v1/revisions/{session_id}/messages
POST /api/v1/revisions/{session_id}/apply
GET /api/v1/revisions/{session_id}
```

### 8.5 AI 任务

```http
GET /api/v1/ai-tasks/{task_id}
POST /api/v1/ai-tasks/{task_id}/retry
```

---

## 9. Linux 部署方案

### 9.1 推荐部署目录

```text
/opt/ai-recruitment-judge/
├── backend/
├── frontend/
├── deploy/
├── storage/
│   ├── uploads/
│   ├── reports/
│   └── logs/
├── docker-compose.yml
└── .env
```

### 9.2 Docker Compose 服务

推荐包含：

```text
postgres
redis
backend
worker
frontend
nginx
```

qwenpaw 可以有两种部署方式：

方案 A：qwenpaw 保持现有部署，新系统通过 `QWENPAW_BASE_URL` 调用。

方案 B：qwenpaw 后续也放入同一个 Docker Compose，但这需要确认 qwenpaw 的完整依赖、启动方式、配置文件和模型密钥。

第一版建议使用方案 A，减少改造成本。

### 9.3 Nginx 路由

推荐：

```text
https://hr-ai.example.com/
  -> frontend

https://hr-ai.example.com/api/
  -> backend:8000
```

qwenpaw 不暴露给普通前端用户，只允许 backend 或 VPN 内网访问。

---

## 10. MVP 实施顺序

### 阶段一：基础档案系统

目标：候选人和 AI 结果能稳定入库。

内容：

- 候选人 CRUD
- 简历上传
- 面试文本上传
- 文件存储
- PostgreSQL 表结构
- 候选人详情页

### 阶段二：qwenpaw 接入

目标：后端可以通过 HTTP 调用 qwenpaw。

内容：

- qwenpaw client
- payload builder
- result parser
- ai_tasks 表
- worker 执行任务
- 任务状态轮询
- 失败重试

### 阶段三：简历和面试评价入档

目标：简历筛选、初试、复试、终试结果完整归档。

内容：

- 简历筛选入库
- 面试评价入库
- evaluation_versions 版本表
- Markdown 报告展示
- 结构化评分展示

### 阶段四：对话修正

目标：HR 可以对 AI 评价进行修正，并保存新版本。

内容：

- revision_sessions
- revision_messages
- 调 qwenpaw 修正任务
- 修正版确认入档
- 历史版本对比

### 阶段五：扩展场景

目标：接入员工生命周期评价。

内容：

- 试用期评价
- 答辩评价
- 转正评价
- 季度盘点
- 人才画像沉淀

---

## 11. 需要用户提供的信息

以下信息需要在正式开发前补充。

### 11.1 qwenpaw 服务信息

```text
qwenpaw 访问地址：
qwenpaw 是否有鉴权：
qwenpaw API Key 获取方式：
qwenpaw 是否只能 VPN 访问：
qwenpaw 是否支持内网服务器互访：
```

### 11.2 qwenpaw 接口信息

请提供以下任意一种：

- `http://<qwenpaw-host>:8088/docs` 页面截图；
- `http://<qwenpaw-host>:8088/openapi.json` 内容；
- 实际调用接口 URL、请求 JSON、返回 JSON。

需要确认：

```text
简历筛选接口路径：
面试评价接口路径：
对话修正接口路径：
是否同一个接口通过参数区分任务：
请求体字段：
返回体字段：
是否支持流式输出：
是否支持固定 JSON 输出：
```

### 11.3 三个 AI 审美官标识

```text
销售智能体 agent_id 或名称：
交付智能体 agent_id 或名称：
研发智能体 agent_id 或名称：
```

如果 qwenpaw 通过不同 URL 或不同配置选择智能体，也需要说明。

### 11.4 输出样例

每类至少提供一个样例：

```text
销售简历筛选输入与输出：
交付简历筛选输入与输出：
研发简历筛选输入与输出：
销售面试评价输入与输出：
交付面试评价输入与输出：
研发面试评价输入与输出：
对话修正输入与输出：
```

### 11.5 服务器与部署信息

```text
Linux 发行版：
服务器 CPU / 内存 / 磁盘：
是否已有 Docker：
是否已有 PostgreSQL：
是否已有 Redis：
是否需要公网访问：
是否只能 VPN 访问：
是否有域名：
是否需要 HTTPS：
```

### 11.6 权限与组织信息

```text
需要哪些用户角色：
谁可以查看所有候选人：
谁可以修改 AI 评价：
谁可以确认修正版入档：
是否需要操作审计：
是否需要按部门隔离候选人：
```

---


当前最适合的落地方式：

```text
保持 qwenpaw 现有服务部署
  ↓
新增 FastAPI + PostgreSQL 档案系统
  ↓
通过 HTTP 调用 qwenpaw
  ↓
把 qwenpaw 结果标准化、版本化、入库
  ↓
通过 Web 界面查看候选人档案和执行人工修正
```

