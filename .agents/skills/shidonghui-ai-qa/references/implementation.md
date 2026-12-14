# 部署、网关和小程序接入

## 1. 把 WeKnora Lite 跑起来

工具用 Git、Linux、Go、支持 CGO 的 C 工具链、Node.js/npm、Make、SQLite、Nginx、微信开发者工具。服务器可沿用已有的腾讯云或其他 Linux 云主机。先检查磁盘、网络、域名和现有占用端口。容量看解析任务峰值、并发问答、索引增长和备份空间。

从 [Tencent/WeKnora 的 Releases](https://github.com/Tencent/WeKnora/releases) 选择经核对的稳定版，把 tag、提交和构建命令记入交接。示例标签 `v0.9.1` 的 Makefile 有 `build-lite` 和 `run-lite`。其他版本读该标签的说明。先用可复制的文本文件试导入，后续 DOCX、PDF、扫描件按实际版本验证解析器。需要独立 docreader 时按该版本的配置启动并限制在内网。扫描件先 OCR，再核对页码与表格。 [安装和 Lite 模式](https://github.com/Tencent/WeKnora/blob/main/website-docs/01-getting-started/02-installation.md) · [文档解析](https://github.com/Tencent/WeKnora/blob/main/website-docs/03-features/03-document-parsing.md)

```sh
git clone --depth 1 --branch v0.9.1 https://github.com/Tencent/WeKnora.git
cd WeKnora
git rev-parse HEAD
cp -n .env.lite.example .env.lite
chmod 600 .env.lite
```

在 `.env.lite` 内配置 `SYSTEM_AES_KEY` 和 `JWT_SECRET`，分别用 `openssl rand -hex 16` 和 `openssl rand -hex 32` 生成并从安全入口保存。配置或保留 `DB_DRIVER=sqlite`、`RETRIEVE_DRIVER=sqlite`、`STREAM_MANAGER_TYPE=memory`、`STORAGE_TYPE=local`。用 `DB_PATH` 和 `LOCAL_STORAGE_BASE_DIR` 指向可写持久目录。核对 `SERVER_HOST=127.0.0.1` 和 `SERVER_PORT=8081`。建管理员账户前确认管理入口仅目标操作者可达。

```sh
make run-lite
# 另一个终端，示例经 SSH 查看远端管理界面。
ssh -N -L 8081:127.0.0.1:8081 server-user@server.example.com
```

浏览器访问 `http://127.0.0.1:8081/` 注册并登录。已有服务占用此端口时更换本地转发端口。远端交付用 `make build-lite` 再由 systemd 非 root 用户启动。记录 `WorkingDirectory`、`EnvironmentFile`、`ExecStart` 和数据目录。按该版本的打包清单保留配置、迁移和解析依赖。回读 systemd、监听地址、管理页、数据库和样本文档解析。多人值守时可跨 VPN/内网访问管理页。需要公开后台时沿用成熟的管理员认证与访问控制。

目标规模超过 Lite 的单机限制时，以同一 API 契约切换 WeKnora 标准版。它用 Compose 和独立数据库、队列，切换前需验证迁移和检索结果。先测现有 Lite 的用量、成本与延时。

## 2. 建一个面向问答的 Agent

1. 按[知识库建库与调优](knowledge.md)建立三个模型、一个文档库，导入样本并完成索引。以空间所有者创建一份仅供问答的服务凭据，按版本授予最小所需权限，例如会话与聊天。管理和导入使用独立账号或凭据。
2. Agent 选快速问答，挑明确的知识库，绑定生成和重排模型，开启引用，关闭外部工具和联网，先单轮。用管理页直接发同一题，回看命中切片再看答案。
3. 记录 `WEKNORA_BASE`、`WEKNORA_AGENT_ID` 和目标版本所需认证方式。按版本使用服务端 `X-API-Key` 或支持的服务账号 JWT 流程。确定 API Key 能创建会话与运行绑定 Agent。若选用 JWT，将登录和续期集中在代理端，收到首次 401 时只对尚未输出的请求刷新一次。上游凭据和厂商模型 Key 存在服务端。

[WeKnora 快速开始](https://github.com/Tencent/WeKnora/blob/main/website-docs/01-getting-started/03-quickstart.md) · [认证与 SSE](https://github.com/Tencent/WeKnora/blob/main/website-docs/04-api/01-api-overview.md)

## 3. 实现 Node.js 网关

```text
小程序 → Nginx HTTPS → POST /api/agent/chat → 网关 → WeKnora Agent
                                              → WeKnora SSE → NDJSON → 小程序
```

- **鉴权和会话。** 小程序用自己的 AppID，复用项目的登录或用 `wx.login` 后端换取身份，服务端签发应用会话。权限按服务端用户与权益表校验。用「已验证用户、对话 ID」绑定 WeKnora 会话，使用持久存储加唯一约束或等价机制。新会话时先调用 `POST /api/v1/sessions`，提交 `agent_id` 和不含原始个人信息的标题。单轮与否由 Agent 设置控制。客户端提供的 `user_id` 只用于兼容原契约，可完全忽略。禁止客户端指派上游 session、Agent、模型或知识库范围。体验阶段用隔离测试账号。
- **输入和调用。** 兼容下面的请求格式时，兼容 `messages[].content` 的字符串和 `[{type:"text",text:"…"}]` 两种写法，并只取最近一条非空 user 文本，限制问题字数、整体大小和并发。用 `POST /api/v1/agent-chat/:session_id`，提交 `query` 与服务端选定的 `agent_id`。上游认证、数据库和 URL 均与前端隔离。内部记录 request ID、状态、耗时和用量，避免正文或凭据入日志。
- **流适配。** 按 SSE 帧解码，上游 `response_type=answer` 对应文本增量，`references` 对应可展示来源，`complete` 作为完成条件。按所固定版本的字段和最终文本语义处理，过滤 thinking、工具和内部错误。引用只展示可公开的标题、章节和允许访问的链接。小程序兼容契约下可整理为 `replace` 或最终 `done.text`。断连、超时、空答案和上游报错都应进入可重试失败。客户端断开时取消上游。已向上游发出的失败请求不得自行循环重试。
- **限流与重试。** 对经过认证的用户及 IP 做限频，再控制全局并发与请求超时。一次有效问答生成一个客户端请求号，服务端关联记录，避免按钮双击或网络重试造成重复调用与扣次。配置预算预警。HTTP 401/403/429 等预检失利用普通 JSON，已开流的失败用 `error` 事件。
- **来源可信。** 即使模型打开引用，也需核对来源 ID 属于本次召回、目标用户有权看。命中空或只有低相关证据时走约定的回退。原始切片可能含运营素材或不可公开全文，返回前先做过滤。

[WeKnora 会话与 Agent 流协议](https://github.com/Tencent/WeKnora/blob/main/website-docs/04-api/02-api-chat.md)

原版请求结构，可用于开发独立小程序页。

```json
{"user_id":"demo","conversation_id":"demo-conversation","stream":true,"stream_format":"events","messages":[{"role":"user","content":[{"type":"text","text":"样本里的报名邮箱是什么？"}]}]}
```

网关返回 UTF-8 NDJSON，每行一个 JSON 对象。`done.text` 是可独立显示的全文，前端替换而非追加。可选的 `replace` 也给全文。

```json
{"type":"delta","text":"样本文档给出的"}
{"type":"delta","text":"邮箱为 learn@example.com。"}
{"type":"done","text":"样本文档给出的邮箱为 learn@example.com。\n来源：星桥工作坊报名说明"}
```

Nginx 按自己的 HTTPS 站点套用以下位置块。代理在 `2035` 监听本机，网关也发送 `X-Accel-Buffering: no` 和 `Cache-Control: no-cache, no-transform`。若上层还有 CDN，关闭该路径缓存与压缩缓冲。对比同一个假上游在直连代理与公网链路里的首段时间。

```nginx
location = /api/agent/chat {
    client_max_body_size 32k;
    proxy_pass http://127.0.0.1:2035;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 65s;
    gzip off;
}
```

## 4. 实现微信小程序页

- 页面有问答输入、发送/停止、失败重试、复制、历史、新建会话和 AI 内容标识。用自己的品牌和主题。界面关于资料留存的文字与真实后端保持一致。
- 使用 `wx.request({ enableChunked: true, dataType: "text" })`，在 `onChunkReceived` 用增量 UTF-8 解码，按行缓冲。覆盖中文跨字节、JSON 跨 TCP 块、一块多行，没收到分块回调时只解析一次完整响应。仅 HTTP 200、收到 `done` 且有有效正文时标记完成。
- 流中断保留已显示内容并标失败。停止用 `RequestTask.abort()`。切换会话或页面卸载时终止旧流，通过请求号防旧回调覆写当前页面。
- 正式 AppID 在微信公众平台配置 HTTPS request 合法域名。开发者工具的跳过域名校验只用于本机排障。真机验证合法域名、证书、基础库能力和首次授权。上报隐私字段和第三方实际处理路径按目标小程序确认。
- 本机历史与服务器留存有不同作用域。实现只删本机时在界面标清范围。实现服务端删除时同时校验会话归属、上游删除结果和备份保留策略。

[微信 wx.request 文档](https://developers.weixin.qq.com/miniprogram/dev/api/network/request/wx.request.html) · [微信小程序网络说明](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html) · [微信隐私授权说明](https://developers.weixin.qq.com/miniprogram/dev/framework/user-privacy/PrivacyAuthorize.html)
