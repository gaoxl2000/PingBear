# 架构说明

## 一句话

把多个信息源变成可筛选、可归档、可提问、能持续生长的本地科研工作台。

```
来源            采集                理解                    产出
─────────────────────────────────────────────────────────────────────
HF / 小红书 / 博客 / GitHub / 个人链接 / 微信
                    ↓
采集、OCR、去重、编号和来源级状态
                    ↓
Codex 通俗简介 → 归档 → 费曼式深读 → 逐条问答
                    ↓
专题 / 最佳实践 / 研究脉络 / 自动科研 / Rubrics
```

## 组件

| 模块 | 职责 | 关键点 |
|---|---|---|
| `research.py` | 底座：HF、抓取、日报、归档、索引 | 直连/代理/镜像兜底 |
| `morning.py` | 每日总调度 | 来源独立；写来源级状态并支持补跑 |
| `xhs.py` / `xhs_following.py` | Tabris、关注与收藏 | 截图 OCR、原论文匹配、登录态留在本机 |
| `blogs.py` / `github_trending.py` | 官方研究源与 GitHub 热门 | 抓取与摘要均可独立失败 |
| `inbox.py` | 手贴链接与微信转发链接 | arXiv / 小红书 / 普通网页分流 |
| `knowledge.py` / `library.py` | 深读、专题、问答和归档搜索 | 保护手写备注；问答写入沉淀 |
| `proposal.py` / `cookbook.py` | 自动科研提案、最佳实践 | 增量生长并保留证据和分歧 |
| `industry.py` / `industry_graph.py` / `survey.py` | 六阶段业界洞察、多轮调研 | 证据依赖、阶段产物、可重做 |
| `research_lineage.py` / `flywheel.py` | 方向收敛与每日闭环 | 状态可恢复，失败可见 |
| `rubrics/` | 独立个人评价体系 | 情境匹配、挂载开关、复杂任务执行卡 |
| `weixin_bridge.py` / `notify.py` / `reminders.py` | 微信、PushPlus、待办 | 会话窗口兜底；凭据仅在本机私有目录 |
| `.obsidian/plugins/research-archive` | Obsidian 交互 | 问答、备注、归档、目录、索引与状态面板 |

## 数据流与状态

```
.research/
├── raw/<date>.json          HF 原始快照（含来源、抓取时间、用的直连/代理/镜像）
├── candidates/<date>.json   候选论文（含关键词命中的主题与打分）
├── digests/<date>.json      已发布的编号映射（归档靠它反查）
├── reviews/<date>.*.json    模型产出的中文 JSON
├── xhs/                     target.json(用户+token)、seen.json、digests、images、notes
├── blogs/                   seen.json、digests、cache
├── inbox/                   seen.json、digests、items.json
├── knowledge/               deepen/ topics/ ask/ answers/ cache/ logs/
├── ideas.json  backfill.json  morning-status.json
└── logs/
```

**归档 ID 规则**（插件与脚本共用）：

| 来源 | ID | 归档文件名 |
|---|---|---|
| 论文 | arXiv 编号 `2609.12345` | `论文/<主题>/<论文标题>.md` |
| 小红书 | `xhs-<笔记ID>` 或 `xhs-<笔记ID>-<序号>` | 同上（认出论文时用 arXiv 编号） |
| 我的链接（网页） | `link-<哈希>` | 同上 |
| 官方博客 | `blog-<哈希>`（含 arXiv 链接时用编号） | 同上 |

所有编号只用于稳定关联；显示名和文件路径使用真实标题。身份、备注、问答沉淀和来源引用分开保存。

## 两档语言标准

- **日报/采集卡片**：面向快速筛选，写成**小学生也能看懂**的大白话，不用术语。
- **归档后的深读**：面向复用，**费曼式**——「做了什么 → 结果 → 说明什么」，专业词当场解释。

## 可扩展点

1. **加来源**：`blogs.py` 的 `SOURCES` 加一条（RSS 或列表页 + 渲染开关）；或新写一个采集脚本，产出与其他源一致的 digest 结构即可。
2. **改语言风格**：改 `配置/提示词-深读.md` 与各脚本里的 prompt 段。
3. **换模型**：模型调用走 `~/.local/bin/codex --profile deepseek exec`；凭据配置见 `docs/SECURITY.md`。
4. **接新出口**：`weixin_bridge.py` 的 `push()` 是出口抽象，接邮件/iMessage 只需加一个函数。

## 隐私与凭据边界

- `.research/`、日报、论文、专题、问答、提案、登录态和生成输出不进入产品提交。
- 模型 Key 走 Codex 登录态或 macOS 钥匙串；仓库只保存占位符。
- `scripts/secret_scan.py` 只输出命中位置和类型，不输出密钥原值。
- 凭据曾进入聊天或 Git 历史时，以轮换为准；删除当前文件不等于收回旧值。
