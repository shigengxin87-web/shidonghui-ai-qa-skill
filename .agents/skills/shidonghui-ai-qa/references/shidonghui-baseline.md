# 石董会现网基线

2026-12-15 回读了现网代理的非密钥配置、监听状态、模型记录、知识库索引和 Agent 设置。交叉比对 Git 主干及近次交付记录。以下端口为原项目对照，朋友项目自行分配。

| 层 | 现网配置 |
| --- | --- |
| 小程序 | 微信原生问答页，调用 HTTPS `POST /api/agent/chat`，逐行 JSON 流式回复，含本机历史、新会话、复制、重试与 AI 标识 |
| 网络和网关 | Nginx 对外提供 HTTPS，Node.js `agent-proxy` 在本机 `2035`，`platform=weknora` |
| RAG | 腾讯 WeKnora Lite，本机 `8081`。生产库使用 SQLite，关键词索引用 FTS5，向量维度索引为 1024 |
| 导入与检索 | 一个绑定的文档型知识库，启用向量和关键词索引。库级切片长度和重叠为 0、分隔符为空，服务全局配置为 512/50。实际抽查已入库切片长度随原文和入库批次变化。512/50 是全局配置值 |
| 生成 | WeKnora 的 KnowledgeQA 模型记录 `deepseek-chat`，DeepSeek 官方 API `https://api.deepseek.com/v1`。新项目以供应商当前模型 ID 为准 |
| 向量和重排 | 硅基流动 `https://api.siliconflow.cn/v1`，Embedding 为 `BAAI/bge-m3`，Rerank 为 `BAAI/bge-reranker-v2-m3` |
| Agent | 快速问答，绑定指定知识库，候选 Top K 50，向量阈值 0.5、关键词阈值 0.3，重排阈值 0.35、保留 Top K 5。温度 0.3，最大生成 1500 tokens，引用开，思考、多轮、问题改写、问题扩展、联网和外部工具关闭 |
| 未命中 | 现网配置的回退策略为 `model`。朋友的资料型问答默认采用固定回退。若需要原版的通用模型回退，由用户选择，并在回复中明确知识库未命中 |
| 管理 | 自建 `/ai-admin/` 经 Nginx 反代到本机管理服务 `8090`，供运营者日常使用。新项目可直接使用 WeKnora 自带管理界面完成建库、上传、索引、配置和测试，按需再加自建界面 |
| 会话 | 代理以服务器计算出的作用域关联上游会话，调用 `POST /api/v1/sessions` 和 `POST /api/v1/agent-chat/:session_id`，将上游 SSE 转成小程序事件。当前 Agent 采用单轮知识问答。本机页面有历史，WeKnora 的会话和消息亦会留存 |
| 费用方向 | 对话调用由 DeepSeek 开发者账号承担，向量和重排走硅基流动账号。核对的问答代码路径未发现小程序内收银台、商户下单或支付回调。实际充值金额、发票和会员在其他渠道的收费方式未查证 |

石董会代码历史中出现过 ADP、Dify 兼容代理和自研 BM25 RAG，也保留了相关 README 与部署目录。识别当前路径时，以生效的代理配置、监听进程、Agent 绑定和数据库索引为准。

复刻范围包括问答行为、接入方式和运营工作流。用朋友的品牌、身份、AppID、库和凭据。不要从此文档推断能使用原站服务、原始语料或私有仓库。对接微信认证、支付与模型可用性时，查看目标主体当前后台。

[WeKnora 安装文档](https://github.com/Tencent/WeKnora/blob/main/website-docs/01-getting-started/02-installation.md) · [SQLite 检索引擎](https://github.com/Tencent/WeKnora/blob/main/website-docs/03-features/05-retrieval-engines.md) · [聊天接口](https://github.com/Tencent/WeKnora/blob/main/website-docs/04-api/02-api-chat.md)
