# 数据库设计文档

## ER 概览

核心表关系：

```
candidates (1) ──── (N) resumes
candidates (1) ──── (N) interviews
candidates (1) ──── (N) evaluation_versions
candidates (1) ──── (N) revision_sessions
candidates (1) ──── (N) file_assets
resumes (1) ──── (N) evaluation_versions
interviews (1) ──── (N) evaluation_versions
revision_sessions (1) ──── (N) revision_messages
```

## 表结构

### candidates（候选人主表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| name | VARCHAR(64) | 姓名 |
| phone | VARCHAR(32) | 手机号 |
| email | VARCHAR(128) | 邮箱 |
| gender | VARCHAR(8) | 性别 |
| age | INTEGER | 年龄 |
| city | VARCHAR(64) | 城市 |
| current_company | VARCHAR(128) | 当前公司 |
| target_position | VARCHAR(128) | 目标岗位 |
| position_type | VARCHAR(32) | 岗位类型：sales/delivery/development |
| source | VARCHAR(64) | 来源 |
| status | VARCHAR(32) | 状态（流转见下方） |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |

状态流转：`new → resume_uploaded → resume_screened → interview_first → interview_second → interview_final → offer → hired / rejected`

### resumes（简历表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| candidate_id | INTEGER FK | 候选人ID |
| file_asset_id | INTEGER FK | 文件资产ID |
| raw_text | TEXT | 简历原始文本 |
| position_type | VARCHAR(32) | 岗位类型 |
| classification | VARCHAR(32) | 黑名单/灰名单/白名单 |
| recommendation | VARCHAR(64) | 推荐意见 |
| total_score | INTEGER | 综合评分 |
| ai_result_json | TEXT | AI结果JSON |
| ai_report_markdown | TEXT | AI报告Markdown |
| skill_name | VARCHAR(64) | 技能名称 |
| model_version | VARCHAR(64) | 模型版本 |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |

### interviews（面试评价表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| candidate_id | INTEGER FK | 候选人ID |
| round_type | VARCHAR(32) | first/second/final |
| round_name | VARCHAR(32) | 初试/复试/终试 |
| interviewer | VARCHAR(64) | 面试官 |
| interview_time | TIMESTAMPTZ | 面试时间 |
| transcript_text | TEXT | 面试文本 |
| transcript_jsonl | TEXT | 结构化对话 |
| recommendation | VARCHAR(64) | 推荐意见 |
| total_score | INTEGER | 综合评分 |
| ai_result_json | TEXT | AI结果JSON |
| ai_report_markdown | TEXT | AI报告Markdown |
| status | VARCHAR(32) | pending/completed |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |

### evaluation_versions（评价版本表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| candidate_id | INTEGER FK | 候选人ID |
| target_type | VARCHAR(32) | resume/interview/probation/... |
| target_id | INTEGER | 目标记录ID |
| version_no | INTEGER | 版本号 |
| source | VARCHAR(32) | ai/human/ai_after_revision |
| input_snapshot_json | TEXT | 输入快照 |
| result_json | TEXT | 输出结果JSON |
| report_markdown | TEXT | 报告Markdown |
| change_reason | VARCHAR(512) | 修改原因 |
| created_by | INTEGER FK | 操作人 |
| created_at | TIMESTAMPTZ | 创建时间 |

### revision_sessions（修正会话表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| candidate_id | INTEGER FK | 候选人ID |
| target_type | VARCHAR(32) | 目标类型 |
| target_id | INTEGER | 目标ID |
| status | VARCHAR(32) | active/applied/canceled |
| created_by | INTEGER FK | 创建人 |
| created_at | TIMESTAMPTZ | 创建时间 |

### ai_tasks（AI任务表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PK | 主键 |
| task_type | VARCHAR(64) | resume_screening/interview_evaluation/revision |
| candidate_id | INTEGER FK | 候选人ID |
| target_type | VARCHAR(32) | 目标类型 |
| target_id | INTEGER | 目标ID |
| position_type | VARCHAR(32) | 岗位类型 |
| round_type | VARCHAR(32) | 面试轮次 |
| status | VARCHAR(32) | pending/running/success/failed/canceled |
| request_payload_json | TEXT | 请求体JSON |
| response_payload_json | TEXT | 响应体JSON |
| normalized_result_json | TEXT | 标准化结果JSON |
| error_message | TEXT | 错误信息 |
| started_at | TIMESTAMPTZ | 开始时间 |
| finished_at | TIMESTAMPTZ | 完成时间 |
| created_at | TIMESTAMPTZ | 创建时间 |
