# API 设计文档

## 基础信息

- Base URL: `/api/v1`
- 认证方式: Bearer Token (JWT)
- 响应格式: JSON
- 分页参数: `page`, `page_size`（默认20，最大100）

## 认证

### 用户登录

```http
POST /auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "admin123"
}

Response 200:
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

## 候选人

### 候选人列表

```http
GET /candidates?page=1&page_size=20&position_type=sales&status=resume_screened&keyword=张三
```

参数说明：

| 参数 | 类型 | 说明 |
|------|------|------|
| page | int | 页码 |
| page_size | int | 每页数量 |
| position_type | string | 岗位类型筛选 |
| status | string | 状态筛选 |
| classification | string | 简历分类筛选 |
| keyword | string | 姓名/手机号/公司搜索 |
| sort_by | string | 排序字段 |
| sort_order | string | asc/desc |

### 创建候选人

```http
POST /candidates
Content-Type: application/json

{
  "name": "张三",
  "phone": "13800138000",
  "email": "zhangsan@example.com",
  "gender": "男",
  "age": 28,
  "city": "北京",
  "current_company": "某某科技有限公司",
  "target_position": "高级销售经理",
  "position_type": "sales",
  "source": "Boss直聘"
}
```

## 简历

### 上传简历

```http
POST /candidates/{candidate_id}/resumes/upload
Content-Type: multipart/form-data

file: @resume.pdf
```

### AI 分析简历

```http
POST /candidates/{candidate_id}/resumes/{resume_id}/analyze
Content-Type: application/json

{
  "position_type": "sales"
}

Response 202:
{
  "task_id": 1,
  "status": "pending",
  "message": "AI简历分析任务已创建"
}
```

## 面试

### 创建面试记录

```http
POST /candidates/{candidate_id}/interviews
Content-Type: application/json

{
  "round_type": "first",
  "round_name": "初试",
  "interviewer": "李经理",
  "transcript_text": "面试文本内容..."
}
```

### AI 评价面试

```http
POST /candidates/{candidate_id}/interviews/{interview_id}/evaluate

Response 202:
{
  "task_id": 2,
  "status": "pending",
  "message": "AI面试评价任务已创建"
}
```

## AI 任务

### 查询任务状态

```http
GET /ai-tasks/{task_id}

Response 200:
{
  "id": 1,
  "task_type": "resume_screening",
  "status": "running",
  "candidate_id": 1,
  ...
}
```

### 重试失败任务

```http
POST /ai-tasks/{task_id}/retry

Response 200:
{
  "status": "pending",
  "message": "任务已重置为待处理状态"
}
```

## 错误码

| HTTP 状态码 | 说明 |
|-------------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未授权 |
| 403 | 无权限 |
| 404 | 资源未找到 |
| 409 | 资源冲突 |
| 422 | 参数校验失败 |
| 500 | 服务器内部错误 |
| 503 | 服务暂不可用 |
