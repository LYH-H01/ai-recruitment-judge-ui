# QwenPaw 外部网页调用与测试方法

创建日期：2026-06-12

## 目标

记录如何从另一个项目或一个简单网页调用 QwenPaw agent，实现：

- 用户在网页输入消息；
- 网页调用 QwenPaw；
- QwenPaw agent 思考并返回回复；
- 页面把回复显示在聊天窗口中；
- 可选上传文件并随消息发送给 agent。

这次验证的 QwenPaw 服务地址：

```text
http://172.16.105.103:8088
```

## 核心结论

外部项目调用 QwenPaw，不需要模拟企业微信的 `bot_id` / `secret` 长连接机制。

更简单的方式是直接调用 QwenPaw 的 HTTP API：

```text
POST /api/console/chat
POST /api/console/upload
```

调用链路：

```text
测试网页 / 外部项目
  -> QwenPaw HTTP API
  -> console channel
  -> 指定 agent
  -> 大模型 provider
  -> SSE 流式返回
```

这和企业微信接入不同。

企业微信接入是：

```text
QwenPaw -> 企业微信 WebSocket 网关
```

外部网页测试是：

```text
网页 -> QwenPaw HTTP API
```

## 测试页文件

本次生成的测试文件位于：

```text
D:\codex\workspace\sessions\2026-06-12_1743_qwenpaw-web-test\outputs
```

主要文件：

```text
qwenpaw-web-test.html
qwenpaw_web_proxy.py
README.md
```

`qwenpaw-web-test.html` 是测试网页。

`qwenpaw_web_proxy.py` 是本地代理脚本，用于绕过浏览器 CORS 限制。

## 推荐启动方式

进入输出目录：

```powershell
cd D:\codex\workspace\sessions\2026-06-12_1743_qwenpaw-web-test\outputs
```

启动本地代理：

```powershell
python qwenpaw_web_proxy.py
```

浏览器访问：

```text
http://127.0.0.1:5177/
```

页面默认 QwenPaw API base：

```text
http://127.0.0.1:5177/qwenpaw
```

代理会转发到：

```text
http://172.16.105.103:8088
```

## 为什么需要代理

如果直接从网页请求：

```text
http://172.16.105.103:8088/api/console/chat
```

而网页来源是：

```text
http://127.0.0.1:5177
```

浏览器会认为这是跨域请求。若 QwenPaw 服务端没有返回：

```text
Access-Control-Allow-Origin
```

浏览器会报：

```text
Failed to fetch
blocked by CORS policy
```

本地代理的作用是让浏览器只访问同源地址：

```text
http://127.0.0.1:5177/qwenpaw/...
```

再由 Python 代理转发到真实 QwenPaw 服务。这样浏览器不会触发跨域拦截。

## 服务端 CORS 根治方案

QwenPaw 支持通过环境变量开启 CORS：

```text
QWENPAW_CORS_ORIGINS
```

例如：

```powershell
$env:QWENPAW_CORS_ORIGINS="http://127.0.0.1:5177"
```

或 Linux：

```bash
export QWENPAW_CORS_ORIGINS="http://127.0.0.1:5177"
```

设置后需要重启 QwenPaw 服务。

如果已经配置 CORS，网页可以直接把 API base 改为：

```text
http://172.16.105.103:8088
```

## 调用接口

### 聊天接口

```text
POST /api/console/chat
```

请求头：

```http
Content-Type: application/json
X-Agent-Id: default
```

请求体示例：

```json
{
  "channel": "console",
  "user_id": "qwenpaw_web_test",
  "session_id": "web-test-session-001",
  "input": [
    {
      "content": [
        {
          "type": "text",
          "text": "你好"
        }
      ]
    }
  ]
}
```

返回类型是 SSE：

```text
text/event-stream
```

前端需要读取流式响应中的 `data: ...` 事件。

### 上传接口

```text
POST /api/console/upload
```

请求体使用 `multipart/form-data`，字段名：

```text
file
```

上传成功后会返回文件路径，例如：

```json
{
  "url": "...",
  "file_name": "...",
  "size": 12345
}
```

然后可以把文件作为 content part 传给 `/api/console/chat`：

```json
{
  "type": "file",
  "file_url": "上传接口返回的 url",
  "filename": "文件名"
}
```

## Agent 与会话

页面左侧有：

```text
Agent ID
Session ID
Auth token
```

`Agent ID` 对应请求头：

```http
X-Agent-Id: default
```

如果要调用其他 agent，就改成对应 agent ID。

`Session ID` 用于保持上下文。相同 session ID 会继续同一段对话；新 session ID 会开启新会话。

`Auth token` 仅在 QwenPaw 开启认证时需要。

## 本次排查记录

### 1. CORS 报错

浏览器报错：

```text
Access to fetch at ... has been blocked by CORS policy
No 'Access-Control-Allow-Origin' header is present
```

原因：网页来源 `127.0.0.1:5177` 请求了 `172.16.105.103:8088`，QwenPaw 没有开启 CORS。

解决：增加本地代理 `qwenpaw_web_proxy.py`，或在 QwenPaw 服务端设置 `QWENPAW_CORS_ORIGINS`。

### 2. 页面收到事件但没有回复

页面显示：

```text
Finished, but no text was parsed. Events received: 3
```

Debug 中实际有错误：

```text
MODEL_UNAUTHORIZED_ACCESS
Access denied to model: deepseek-v4-flash
```

这说明：

- 网页到 QwenPaw 的调用已经成功；
- QwenPaw 已经收到消息并开始处理；
- 失败点在 QwenPaw 调用模型 provider 时；
- 当前配置的模型 `deepseek-v4-flash` 没有权限。

解决：在 QwenPaw 控制台修改模型配置，换成当前账号有权限的模型，例如之前可用的 `deepseek-chat`，或修正 API key / base_url / provider 配置。

### 3. 两层权限不要混淆

能把消息发送给 QwenPaw，只证明这一段成功：

```text
网页 -> QwenPaw
```

但 QwenPaw 还需要继续调用模型：

```text
QwenPaw -> 模型服务商
```

`MODEL_UNAUTHORIZED_ACCESS` 是第二段失败，不是网页调用 QwenPaw 失败。

## 验证成功的判断

代理终端出现：

```text
Proxy POST http://172.16.105.103:8088/api/console/chat
"POST /qwenpaw/api/console/chat HTTP/1.1" 200
```

页面左侧 Debug 出现：

```text
chat status 200
event 1: ...
```

如果模型配置正常，聊天窗口会显示 agent 回复。

## 后续复用建议

如果另一个正式项目要接入 QwenPaw，可以直接复用这个思路：

```text
前端 / 后端服务 -> POST /api/console/chat -> 读取 SSE -> 展示回复
```

生产环境建议：

- 不要让浏览器直接暴露 QwenPaw 内网地址；
- 用自己的后端做代理；
- 后端统一管理 `X-Agent-Id`、认证 token、文件上传；
- 对外提供业务自己的 API；
- QwenPaw 服务本身放在内网或反向代理后面；
- 开启必要的鉴权与访问控制。

#QwenPaw #Agent #API #SSE #CORS #Obsidian记录

## Skills 管理测试功能补充

更新日期：2026-06-15

测试页后来新增了一个右侧 `Skills` 面板，用于测试外部网页是否能访问当前 QwenPaw agent 的 skill 信息，并做有限编辑。

测试页仍位于：

```text
D:\codex\workspace\sessions\2026-06-12_1743_qwenpaw-web-test\outputs\qwenpaw-web-test.html
```

本地代理脚本仍位于：

```text
D:\codex\workspace\sessions\2026-06-12_1743_qwenpaw-web-test\outputs\qwenpaw_web_proxy.py
```

### 支持的功能

右侧 `Skills` 面板目前支持：

- 根据左侧 `Agent ID` 获取当前智能体的 skill 列表；
- 显示 skill 名称、启用状态、描述、channels、tags、更新时间；
- 选择某个 skill；
- 查看和编辑 `SKILL.md`；
- 查看和编辑 skill 下的 Markdown 引用文件；
- 知道 skill 下有哪些脚本文件或数据文件；
- 启用或禁用某个 skill；
- 保存 `SKILL.md` 后触发 QwenPaw agent reload。

### 使用方式

启动代理：

```powershell
cd D:\codex\workspace\sessions\2026-06-12_1743_qwenpaw-web-test\outputs
python qwenpaw_web_proxy.py
```

浏览器访问：

```text
http://127.0.0.1:5177/
```

在页面右侧：

```text
Refresh -> 选择 skill -> 选择 File -> 预览或编辑 -> Save
```

### 涉及的 QwenPaw API

获取当前 agent 的 skill 列表：

```text
GET /api/skills
```

请求头：

```http
X-Agent-Id: default
```

保存 `SKILL.md`：

```text
PUT /api/skills/save
```

启用 skill：

```text
POST /api/skills/{skill_name}/enable
```

禁用 skill：

```text
POST /api/skills/{skill_name}/disable
```

### 为什么不能直接通过 QwenPaw API 读取 SKILL.md

一开始页面尝试读取：

```text
GET /api/skills/{skill_name}/files/SKILL.md
```

结果返回：

```text
404 File not found
```

原因是 QwenPaw 的 `load_skill_file` 接口出于安全限制，只允许读取：

```text
references/...
scripts/...
```

不允许通过这个接口读取 skill 根目录下的：

```text
SKILL.md
```

不过 `GET /api/skills` 返回的 skill 列表中本身已经包含 `content` 字段，即 `SKILL.md` 内容，所以页面后来改为直接从列表结果读取 `SKILL.md`。

### references 和 scripts 文件读取

QwenPaw 官方接口允许读取：

```text
GET /api/skills/{skill_name}/files/references/xxx.md
GET /api/skills/{skill_name}/files/scripts/xxx.md
```

但为了统一处理本地调试，并支持保存 Markdown 引用文件，代理脚本新增了受限的本地接口：

```text
GET /local/skill-file?agent=default&skill=CR&path=references/xxx.md
PUT /local/skill-file?agent=default&skill=CR&path=references/xxx.md
```

这个本地接口只允许访问：

```text
C:\Users\lyh\.qwenpaw\workspaces\<agent>\skills\<skill>\
```

下方的文件，避免任意读写磁盘。

### 当前访问限制

为了安全和简化测试页，当前页面只允许打开和编辑 Markdown 文件：

```text
SKILL.md
references/*.md
scripts/*.md
*.markdown
```

对于脚本和数据文件，例如：

```text
scripts/*.py
scripts/*.json
scripts/*.js
scripts/*.ts
```

页面只在文件下拉框中显示它们存在，但不会打开、预览或编辑。

用户点击这些非 Markdown 文件时，页面会提示：

```text
This file exists, but preview/edit is disabled in this test page.
Only Markdown skill files can be opened here.
```

并禁用编辑器，防止误改脚本文件。

### 编辑器视图优化

右侧 skill 编辑器已经加宽，并增加了 `Wide` 按钮。

`Wide` 用于把页面切换成更偏向 skill 编辑的布局：

```text
左侧配置区域变窄
中间聊天区域变窄
右侧 skill 编辑区域变宽
```

适合查看较长的 `SKILL.md` 或引用 Markdown 文件。

### 重要注意事项

保存 `SKILL.md` 使用 QwenPaw 官方接口：

```text
PUT /api/skills/save
```

它会触发 QwenPaw 的 agent reload。

保存 `references/*.md` 或 `scripts/*.md` 目前使用本地代理直接写文件，不一定自动触发 agent reload。如果修改的是 agent 运行时依赖的重要说明，保存后建议刷新 skill 或重启/等待 QwenPaw reload。
