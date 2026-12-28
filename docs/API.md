# 接口约定

所有 JSON POST 请求带 `Content-Type: application/json` 与 `X-Requested-With: campus-repair`。服务不开放跨域访问。登录通过 HttpOnly / SameSite=Strict Cookie 维持一小时会话，退出失效。身份不能由请求体、查询参数或提示词传入。

| 方法 | 路径 | 请求 | 成功 |
|---|---|---|---|
| GET | /health | 无 | 200，进程存活、版本（不表示数据库就绪） |
| POST | /api/login | username、password | 200，设置会话 Cookie |
| GET | /api/me | Cookie（可选） | 200，当前 user 或 null |
| POST | /api/logout | {} | 200，撤销会话 |
| GET | /api/tickets/R042 | Cookie | 200，ticket |
| GET | /api/tickets/latest | Cookie | 200，本人最近提交记录 |
| POST | /api/chat | message | 200，answer、citations、trace |

工单返回字段：number、status、description、updated_at。不会返回 owner。trace 是可复现的工具名称与业务参数，不包含模型思维过程。每个 JSON 响应包含 request_id，响应头提供 X-Request-ID。

| HTTP 状态 | 含义 |
|---|---|
| 400 | 无效编号或输入；工单号要求 R 加三位数字 |
| 401 | 未登录、会话失效或登录失败 |
| 403 | POST 缺少来源校验头 |
| 404 | 工单不存在或属于他人，统一提示找不到可查看的工单 |
| 413 / 415 | 请求体过大 / Content-Type 错误 |
| 503 | 工单读取超时或不可用，提示稍后重试 |
| 500 | 未预期的内部异常，通用提示 |

聊天查询失败同样保留对应 HTTP 状态。缺少工单编号时，聊天返回 200 并请用户补充。指南无匹配时返回 200 和无法确认。用户输入不支持 SQL、任意工具名称或 owner 参数。

本机请求示例：

```bash
curl -c /tmp/campus-repair.cookies http://127.0.0.1:8000/api/login \
  -H 'Content-Type: application/json' -H 'X-Requested-With: campus-repair' \
  -d '{"username":"A","password":"classroom-A-change-me"}'
curl -b /tmp/campus-repair.cookies http://127.0.0.1:8000/api/tickets/R042
```
