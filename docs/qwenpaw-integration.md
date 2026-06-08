# qwenpaw AI 审美官接入文档

## 接入架构

```text
业务后端 → AI Task (Celery Worker) → HTTP → qwenpaw 服务
                                                      ↓
                                              返回 JSON/Markdown
                                                      ↓
业务后端 ← 解析标准化 ← Result Parser
```

## 核心模块

### 1. HTTP Client

`backend/app/integrations/qwenpaw/client.py`

- 基于 httpx.AsyncClient 的异步 HTTP 客户端
- 支持超时配置（默认300秒）
- 支持 Bearer Token 鉴权
- 统一的错误处理和日志记录

### 2. Payload Builder

构建三种任务的请求体：

- `build_resume_screening_payload()` — 简历筛选
- `build_interview_evaluation_payload()` — 面试评价
- `build_revision_payload()` — 对话修正

### 3. Result Parser

将 qwenpaw 返回结果标准化为统一 JSON 格式：

- 处理直接 JSON 返回（校验 + 字段归一化）
- 处理 Markdown 返回（正则提取关键字段）
- 评分提取、分类识别

### 4. Output Schema

标准化的 Pydantic 输出模型：

```python
class ResumeScreeningResult(BaseModel):
    classification: str       # 黑名单/灰名单/白名单
    recommendation: str       # 推荐意见
    total_score: int          # 综合评分
    scores: list[ScoreItem]   # 各维度评分
    highlights: list[str]     # 亮点
    risk_points: list[str]    # 风险点
    report_markdown: str      # 完整 Markdown 报告
```

## 需要确认的信息

### 服务信息

- [ ] qwenpaw 访问地址
- [ ] 是否需要鉴权
- [ ] API Key 获取方式
- [ ] VPN 访问限制

### 接口信息

- [ ] 简历筛选接口路径
- [ ] 面试评价接口路径
- [ ] 对话修正接口路径
- [ ] 是否同一接口通过参数区分
- [ ] 请求体字段格式
- [ ] 返回体字段格式
- [ ] 是否支持流式输出
- [ ] 是否支持固定 JSON 输出

### AI 审美官标识

- [ ] 销售智能体 agent_id/名称
- [ ] 交付智能体 agent_id/名称
- [ ] 研发智能体 agent_id/名称

### 输出样例

- [ ] 各岗位简历筛选输入/输出样例
- [ ] 各岗位面试评价输入/输出样例
- [ ] 对话修正输入/输出样例
