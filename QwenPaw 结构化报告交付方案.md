# QwenPaw 结构化报告交付方案

创建日期：2026-06-16
关联项目：[[QwenPaw 外部网页调用与测试方法]]

## 背景

当前招聘档案系统从 QwenPaw 获取简历分析报告时，主要问题是：

- QwenPaw 的 `/api/console/chat` 返回的是 SSE 聊天流，不是稳定的业务报告接口。
- 聊天流里可能混入模型思考过程、工具调用事件、重复快照、异常文本或编码污染。
- 继续依赖 parser 从自由文本中截取报告，只能降低出错概率，不能保证稳定。
- 前端展示应该只依赖系统确认过的报告产物，而不是直接展示模型原始输出。

因此推荐把“模型生成内容”和“系统交付报告”拆开：

```text
QwenPaw 负责分析
Backend 负责校验、模板渲染、入库、展示
```

## 核心原则

不要让 QwenPaw 直接返回最终 Markdown 报告给前端展示。

更稳定的方式是：

```text
1. QwenPaw 返回结构化 JSON
2. Backend 校验 JSON
3. Backend 使用固定模板生成 Markdown 报告
4. Markdown 报告入库
5. 前端只展示入库后的 Markdown
```

也就是说，最终报告文本不是从大模型的一段自由输出中“解析出来”的，而是由本系统 backend 确定性生成。

## 推荐处理流程

```text
用户上传简历
  -> backend 保存原始简历文件
  -> backend 上传简历文件给 QwenPaw
  -> backend 调用 QwenPaw 分析接口或 console chat
  -> QwenPaw 返回结构化 JSON
  -> backend 解析 JSON
  -> backend 用 Pydantic schema 校验字段
  -> backend 做枚举值、分数、数组等归一化
  -> backend 使用模板 render_resume_report(result)
  -> backend 写入 resumes.ai_result_json
  -> backend 写入 resumes.ai_report_markdown
  -> 前端展示 resumes.ai_report_markdown
```

## 数据分层

建议分三层，不要让模型直接对应数据库表结构：

```text
QwenPaw 输出 JSON
  -> Backend 标准化 DTO / Schema
  -> 数据库字段 + Markdown 报告模板
```

### QwenPaw 输出层

QwenPaw 只输出业务语义字段，例如：

- `classification`
- `recommendation`
- `total_score`
- `candidate_summary`
- `scores`
- `highlights`
- `risk_points`
- `evidence`

### Backend Schema 层

Backend 定义强约束 schema，例如 `ResumeScreeningResultV1`。

校验内容包括：

- `schema_version` 必须匹配当前支持版本。
- `classification` 只能是固定枚举。
- `recommendation` 只能是固定枚举。
- `total_score` 必须是 0 到 100 的数字。
- `scores` 必须是数组。
- 每个评分项必须有 `name`、`score`、`max_score`、`comment`。
- `highlights`、`risk_points`、`interview_focus` 必须是字符串数组。
- JSON 校验失败时不能进入展示。

### 数据库层

数据库只拆出需要筛选、排序、检索的字段。

当前项目中建议映射关系：

```text
classification       -> resumes.classification
recommendation       -> resumes.recommendation
total_score          -> resumes.total_score
完整标准 JSON         -> resumes.ai_result_json
backend 生成 Markdown -> resumes.ai_report_markdown
原始 QwenPaw 响应      -> ai_tasks.response_payload_json
```

不建议让 QwenPaw 输出 `resumes.classification` 这类数据库字段名。模型输出应该保持业务语义，数据库映射由 backend 控制。

## JSON 模板

```json
{
  "schema_version": "resume_screening.v1",
  "candidate_summary": "候选人具备 6 年 B 端销售经验，主要负责政企客户开发、渠道维护和项目推进，过往经历与销售岗位有较高相关性。",
  "classification": "whitelist",
  "recommendation": "recommend",
  "total_score": 84,
  "position_match": {
    "score": 86,
    "comment": "候选人具备政企客户拓展和项目型销售经验，客户类型、销售场景与目标岗位较匹配。"
  },
  "scores": [
    {
      "name": "岗位匹配度",
      "score": 86,
      "max_score": 100,
      "comment": "有 B 端销售和政企客户经验，岗位方向匹配。"
    },
    {
      "name": "业务经验",
      "score": 82,
      "max_score": 100,
      "comment": "具备完整销售流程经验，但大项目规模信息还不够充分。"
    },
    {
      "name": "稳定性",
      "score": 78,
      "max_score": 100,
      "comment": "工作经历相对连续，但最近一次换岗原因需要进一步确认。"
    },
    {
      "name": "成长潜力",
      "score": 88,
      "max_score": 100,
      "comment": "过往职责有扩展趋势，具备进一步承担区域客户拓展的潜力。"
    }
  ],
  "highlights": [
    "具备 B 端客户开发经验，熟悉政企销售场景",
    "有从线索跟进到合同落地的完整销售流程经验",
    "过往业绩描述较清楚，具备一定结果导向"
  ],
  "risk_points": [
    "简历中对客单价、项目规模、年度业绩完成率描述不够具体",
    "管理经验和跨部门推进能力需要在面试中进一步验证",
    "最近一次离职或换岗原因需要确认"
  ],
  "interview_focus": [
    "请追问其最大单项目金额、销售周期和个人贡献比例",
    "请验证其是否具备独立拓展新客户的能力",
    "请确认其对目标行业和产品复杂度的适应能力"
  ],
  "evidence": [
    {
      "type": "resume",
      "quote": "负责华北区政企客户开发与渠道维护",
      "reason": "支持其具备政企客户销售经验的判断"
    },
    {
      "type": "resume",
      "quote": "参与多个项目从商机跟进到合同签约",
      "reason": "支持其具备完整销售流程经验的判断"
    }
  ]
}
```

## 枚举建议

### classification

```text
whitelist -> 白名单
graylist  -> 灰名单
blacklist -> 黑名单
```

### recommendation

```text
strong_recommend -> 强烈推荐
recommend        -> 推荐
pending          -> 待定
not_recommend    -> 不推荐
```

## Backend 报告模板示例

```python
def render_resume_report(result: dict) -> str:
    classification_map = {
        "whitelist": "白名单",
        "graylist": "灰名单",
        "blacklist": "黑名单",
    }
    recommendation_map = {
        "strong_recommend": "强烈推荐",
        "recommend": "推荐",
        "pending": "待定",
        "not_recommend": "不推荐",
    }

    position_match = result.get("position_match") or {}
    highlights = "\n".join(f"- {item}" for item in result.get("highlights", [])) or "- 暂无"
    risks = "\n".join(f"- {item}" for item in result.get("risk_points", [])) or "- 暂无"
    interview_focus = "\n".join(f"- {item}" for item in result.get("interview_focus", [])) or "- 暂无"

    score_rows = "\n".join(
        f"| {s.get('name', '')} | {s.get('score', '')} / {s.get('max_score', 100)} | {s.get('comment', '')} |"
        for s in result.get("scores", [])
    ) or "| 暂无 | - | 暂无 |"

    evidence_rows = "\n".join(
        f"| {e.get('type', '')} | {e.get('quote', '')} | {e.get('reason', '')} |"
        for e in result.get("evidence", [])
    ) or "| 暂无 | 暂无 | 暂无 |"

    classification = classification_map.get(result.get("classification"), result.get("classification", ""))
    recommendation = recommendation_map.get(result.get("recommendation"), result.get("recommendation", ""))

    return f"""## 简历分析报告

### 候选人概览

{result.get("candidate_summary", "")}

### 综合结论

- 名单结论：{classification}
- 推进建议：{recommendation}
- 综合评分：{result.get("total_score", "")} 分

### 岗位匹配度

评分：{position_match.get("score", "")} / 100

{position_match.get("comment", "")}

### 核心优势

{highlights}

### 风险点 / 待验证点

{risks}

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
{score_rows}

### 面试追问建议

{interview_focus}

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
{evidence_rows}
"""
```

## 测试 JSON 生成后的报告效果

```markdown
## 简历分析报告

### 候选人概览

候选人具备 6 年 B 端销售经验，主要负责政企客户开发、渠道维护和项目推进，过往经历与销售岗位有较高相关性。

### 综合结论

- 名单结论：白名单
- 推进建议：推荐
- 综合评分：84 分

### 岗位匹配度

评分：86 / 100

候选人具备政企客户拓展和项目型销售经验，客户类型、销售场景与目标岗位较匹配。

### 核心优势

- 具备 B 端客户开发经验，熟悉政企销售场景
- 有从线索跟进到合同落地的完整销售流程经验
- 过往业绩描述较清楚，具备一定结果导向

### 风险点 / 待验证点

- 简历中对客单价、项目规模、年度业绩完成率描述不够具体
- 管理经验和跨部门推进能力需要在面试中进一步验证
- 最近一次离职或换岗原因需要确认

### 评分明细

| 维度 | 分数 | 说明 |
|---|---:|---|
| 岗位匹配度 | 86 / 100 | 有 B 端销售和政企客户经验，岗位方向匹配。 |
| 业务经验 | 82 / 100 | 具备完整销售流程经验，但大项目规模信息还不够充分。 |
| 稳定性 | 78 / 100 | 工作经历相对连续，但最近一次换岗原因需要进一步确认。 |
| 成长潜力 | 88 / 100 | 过往职责有扩展趋势，具备进一步承担区域客户拓展的潜力。 |

### 面试追问建议

- 请追问其最大单项目金额、销售周期和个人贡献比例
- 请验证其是否具备独立拓展新客户的能力
- 请确认其对目标行业和产品复杂度的适应能力

### 判断依据

| 来源 | 原文摘录 | 支撑判断 |
|---|---|---|
| resume | 负责华北区政企客户开发与渠道维护 | 支持其具备政企客户销售经验的判断 |
| resume | 参与多个项目从商机跟进到合同签约 | 支持其具备完整销售流程经验的判断 |
```

## 失败处理策略

不要把格式错误的模型输出展示给用户。

推荐策略：

```text
第一次 JSON 校验失败
  -> 让模型根据原始输出修复为指定 JSON schema
第二次仍失败
  -> AI task 标记 failed
  -> 保存原始响应到 ai_tasks.response_payload_json
  -> 前端提示“AI 输出格式异常，请重试或人工处理”
```

## 方案优点

- 前端永远展示 backend 生成的稳定 Markdown。
- 模型输出不直接进入展示层。
- 报告结构、标题、顺序、表格样式完全可控。
- 数据库字段和模型输出解耦。
- 后续可通过 `schema_version` 平滑升级。
- parser 从主链路降级为历史兼容和异常兜底。

## 后续实施建议

1. 在 backend 新增 `ResumeScreeningResultV1` Pydantic schema。
2. 修改 QwenPaw prompt，要求只输出 `resume_screening.v1` JSON。
3. 新增 `render_resume_report(result)` 模板函数。
4. 修改 `process_ai_task`：先校验 JSON，再渲染 Markdown，再入库。
5. 原始 QwenPaw SSE events 只保存在 `ai_tasks.response_payload_json`，不再用于展示。
6. 保留旧 parser，仅用于历史数据清洗或失败兜底。

#QwenPaw #AI招聘 #结构化输出 #报告模板 #Backend
