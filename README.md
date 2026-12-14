# 石董会 AI 问答复刻 Skill

用自己的资料和微信小程序搭建个人知识库问答。Skill 还原了 WeKnora Lite、DeepSeek、硅基流动、Node.js 网关和小程序流式问答的开发与维护流程。仓库提供脱敏后的实作说明、虚构示例和验收脚本。

## 安装给本地 Agent

把下面这段发给能运行终端和写入项目文件的 AI 编程助手。

> 请读取 https://github.com/shigengxin87-web/shidonghui-ai-qa-skill 的 README，自动拉取仓库，并把 `.agents/skills/shidonghui-ai-qa` 整个目录安装到当前项目的 Skill 目录。Codex 放到 `.agents/skills/shidonghui-ai-qa`，Claude Code 放到 `.claude/skills/shidonghui-ai-qa`。其他客户端以当前版本文档为准。安装前检查同名 Skill，有差异时保留已有文件并告诉我。安装后逐文件与源提交相比，确认客户端能发现，并显式调用 Skill 做一次只读检查。请告诉我 Skill 里的向量模型、重排模型和流式结束事件，并附所在文件路径。最后报告版本、安装路径及实际完成的验证。安装和验证就到这里，开发与部署等我另下指令。

用 Codex 打开此仓库的本地克隆也能在项目里发现 Skill。已经打开的会话可在需要时刷新 Skill 列表或重开目标项目。安装到自己项目时，复制整个目录以保留参考文件和脚本。 [Codex Skills](https://learn.chatgpt.com/docs/build-skills) · [Claude Code Skills](https://code.claude.com/docs/en/skills)

## Skill 内容

- [使用入口](.agents/skills/shidonghui-ai-qa/SKILL.md)
- [石董会现网基线](.agents/skills/shidonghui-ai-qa/references/shidonghui-baseline.md)
- [部署、网关和小程序接入](.agents/skills/shidonghui-ai-qa/references/implementation.md)
- [知识库建库与调优](.agents/skills/shidonghui-ai-qa/references/knowledge.md)
- [模型账单与可选收款](.agents/skills/shidonghui-ai-qa/references/billing.md)
- [上线验收与运维](.agents/skills/shidonghui-ai-qa/references/acceptance.md)
- [示例素材与题表](.agents/skills/shidonghui-ai-qa/assets/demo) · [流式验收脚本](.agents/skills/shidonghui-ai-qa/scripts/check_stream.py)

内容整理与发布由石更新发起。
