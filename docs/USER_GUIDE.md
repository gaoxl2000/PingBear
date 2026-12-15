# 使用指南

这份指南说明如何安装、配置和使用当前版本。它面向第一次接触 PingBear / 科研早报 的使用者，不要求先读完源码。

## 1. 它能帮你做什么

核心流程是：

```text
信息来源 → 本地采集 → 中文筛选简报 → 归档深读 → 主题知识体系 → 自动科研与评价体系
```

当前主要能力：

| 模块 | 作用 |
|---|---|
| 今日简报 | 每天汇总 Hugging Face Daily Papers、小红书 Tabris、公司官方研究发布、你自己的链接和 GitHub 热门项目 |
| 归档与深读 | 点击“归档”后按论文真名和主题保存；独立生成费曼式 takeaways、证据、边界和可复用做法 |
| 我的备注 | 你自己写的内容始终保留在笔记最前部，自动更新不会覆盖 |
| 问答 | 对单条内容提问，答案和沉淀可以进入归档与主题页 |
| 对话搜索 | 用题目关键词、BM25 和带引用问答检索已归档内容 |
| 知识体系 | 维护专题、最佳实践 cookbook、研究脉络和方法分歧 |
| 自动科研 | 把个人备注、已归档论文和新证据连接成每日提案、研究飞轮和视觉方向研究主线 |
| Rubrics | 记录“在什么情境下、出于什么目标、形成什么评价要求”，按情境挂载到后续 CLI 任务 |
| 我的链接 | 一行一个链接，自动分流到 arXiv、小红书或普通网页，生成同款简介、问答和归档入口 |
| 行业调研 | 对一个问题先多轮检索，再核验、比较和给出证据链 |
| 行业洞察 | 六阶段联网调研竞品、能力差异、市场反馈和产品边界 |
| PPT | 两阶段流程：先用 `brainstorm` 明确叙事和逐页提纲，再用 `ppt-master` 生成可编辑稿 |
| 提醒与微信 | 微信转发链接入队、`hhh` 记录灵感、`nnn` 记录待办；PushPlus 可在会话窗口外推送 |
| 自动任务 | 定时采集、补跑、更新 cookbook、总结科研与 rubrics、同步和健康检查 |

所有自动任务都只依赖本机目录；除了具体模型请求、网页请求和用户主动配置的推送，运行数据留在本机。

## 2. 安装

要求：macOS、Python 3.9+、Codex CLI、Obsidian、Google Chrome 和 Xcode Command Line Tools。

```sh
git clone https://github.com/ShuoZhangXJTU/PingBear.git ~/Research
cd ~/Research

# 先看会安装什么，不改系统状态
./install.sh --dry-run

# 确认后执行
./install.sh
```

安装脚本会初始化目录、安装 Obsidian 插件、编译本机 OCR，并安装 macOS LaunchAgent。之后用 Obsidian 打开 `~/Research`，关闭受限模式并启用“科研论文归档”插件。

新克隆包含代码、提示词模板和安装脚本，不包含原作者的私人日报、论文归档、对话、提案或登录态。这些目录在首次安装后创建。

完整安装与排障见 [INSTALL.md](../INSTALL.md)。安全配置见 [SECURITY.md](SECURITY.md)。

## 3. 配置模型和外部服务

### 模型

最简单的做法是使用 Codex 登录态，不在仓库保存 API Key：

```sh
codex login
codex exec --skip-git-repo-check -C ~/Research "回答：连接测试"
```

脚本调用名为 `deepseek` 的 profile。要用自己的 Responses API 提供商，请按 [SECURITY.md](SECURITY.md) 把 Key 存进 macOS 钥匙串，再让 Codex 通过 `[model_providers.xxx.auth]` 读取；不要把 Key 写进 `README`、`config.toml` 示例、`.env.example` 或 Git。

### 可选服务

| 服务 | 配置方式 |
|---|---|
| Hugging Face / arXiv / 官方博客 | 默认可用；网络受限时配置 `RESEARCH_PROXY` |
| 小红书 | 按 [配置/小红书.md](../配置/小红书.md) 扫码一次；登录态留在用户目录 |
| 微信 | 运行 `python3 scripts/weixin_bridge.py login` 扫码绑定 |
| PushPlus | 运行 `python3 scripts/notify.py token`，在隐藏输入中粘贴 token；文件权限自动设为 `0600` |
| PPT | 运行 `./scripts/install_ppt.sh` 安装 PPT 专用技能和隔离依赖 |

`.env.example` 只是环境变量清单，程序不会自动读取它。代理和推送 token 应放在本机 shell、launchd 或程序管理的私有配置中。

## 4. 每天怎么用

### 看简报

后台按定时任务生成简报，直接写入 Markdown。打开 Obsidian 的 `今日简报` 即可；左侧的悬浮目录用于跳转各段，页面上的按钮由本地插件提供。如果只看到普通链接，切换到阅读视图，或到第三方插件设置中启用“科研论文归档”。

历史内容按日期和来源放入 `日报/`。同一条内容只保留稳定的编号；新抓到的条目追加编号。

### 读、问、归档

每条内容通常提供：

- **提问**：回答只依据该条目的论文正文、摘要或小红书截图 OCR；材料不足会明确说明。
- **加备注**：你的手写内容永远保留，且显示在笔记最前部。
- **归档**：保存到 `论文/<主题>/<真实标题>.md`，已归档条目会显示状态。
- **收藏 / 未读 / 最近操作**：从索引进入，不必记住文件名。

归档后系统会补做一次独立深读，然后再更新相关专题与 cookbook。`takeaway` 的标准是给外行也能看懂：说清“做了什么、结果怎样、因此能看到什么”，不把结果写成晦涩结论。

### 找知识

按题目搜归档：

```sh
python3 scripts/search.py "你的标题关键词"
```

对全部已归档内容检索或提问：

```sh
python3 scripts/library.py search --query "harness reward"
python3 scripts/library.py ask --question "这些方法分别在解决什么问题？"
```

主要入口：

| 位置 | 内容 |
|---|---|
| `论文/` | 归档论文，按主题文件夹和真实论文名保存 |
| `专题/` | 主题知识体系与方法分歧 |
| `最佳实践/` | RSI、OPD、RL 等 cookbook，增量维护 |
| `研究脉络/` | 已确认证据形成的研究主线，而不是每日流水账 |
| `问答/` | 单条内容问答与知识助手记录 |
| `索引/` | 标签、目录、收藏、未读和最近操作 |
| `研究路线/` 与 `rubrics/` | 研究选择依据、个人评价体系和审视记录 |

## 5. 自己输入内容

### 贴链接

把链接一行一个放进 `收件箱/我的链接.md`，然后运行：

```sh
python3 scripts/inbox.py process --limit 10
```

系统会按来源分流。arXiv 和普通网页形成论文/文章卡片；小红书笔记会逐张理解截图并尝试找到原论文。处理过的链接写入 `.research/inbox/seen.json`，重复运行不会反复生成。

### 从微信输入

绑定微信后可以使用这些明确前缀：

- 转发小红书或论文链接：进入“我的链接”，供下一次简报处理。
- `hhh ...`：记成一句灵感，后续按主题整理。
- `nnn ...`：记成任务，放到本机待办系统；临近或有冲突风险时再提醒。
- 明确说“归档今天第 2、4 篇”：只归档指定编号。

微信入口有会话窗口限制；需要稳定主动推送时配置 PushPlus。

## 6. 自动科研和 rubrics

### 自动科研

自动科研会把个人主动信号与归档证据分开处理：


- 已归档、你提过的问题、个人备注和灵感是主动信号。
- 日报里“被列出”不等于你真正关注。
- 新发现先保留证据，再形成研究主线、提案或最佳实践；不因每天重读旧摘要而反复“发现同一件事”。

常用命令：

```sh
python3 scripts/proposal.py --limit 6
python3 scripts/research_lineage.py update
python3 scripts/cookbook.py update
python3 scripts/survey.py "你的调研问题"
python3 scripts/industry.py "你的洞察主题"
```

### Rubrics

`rubrics/` 是一个独立模块，记录评价体系而不是普通“用户画像”。它按通道、项目、任务、阶段等具体情境匹配已确认的适用条目，未确认草稿不会生效。

查看当前适用上下文：

```sh
python3 -B rubrics/src/bridge.py --snapshot '{"channel":"cli","project":"research"}'
```

复杂任务可以据实补充复杂度与阶段：

```sh
python3 -B rubrics/src/bridge.py --snapshot \
  '{"channel":"cli","project":"research","task":"实际任务名","complexity":"complex","execution_stage":"assess"}'
```

挂载可以单独打开或关闭；监听的采集与整理不会因为关闭挂载而停止。完整设计见 [rubrics/README.md](../rubrics/README.md)。

## 7. 调研、行业洞察与 PPT

调研问题是开放式的，不是单次搜索：

```sh
python3 scripts/survey.py "工业场景里怎么做数据难度判断"
```

行业洞察按“范围 → 扫描 → 选择 → 核验 → 综合 → 交付”六阶段执行，保留每个阶段的证据、依赖和可重做状态：

```sh
python3 scripts/industry.py "实时多模态交互"
```

PPT 必须先读提纲：

```sh
./scripts/install_ppt.sh
```

随后让 Codex 先用 `brainstorm` 梳理受众、时间线、每页结论和证据，再用 `ppt-master` 生成可编辑 PPTX。`brainstorm` 只用于 PPT。

## 8. 更新代码与保护私人数据

每天自动生成的内容、登录态和研究产物都在忽略目录。更新代码前先确认不会覆盖你的备注和本地配置：

```sh
git status --short
git pull --ff-only
python3 -m unittest discover -s tests -v
python3 scripts/secret_scan.py --tracked
```

不要使用 `git reset --hard` 或强推来“清理”私人文件。提交前明确列出产品文件；密钥命中时先轮换凭据，再脱敏。

## 9. 常见故障

| 现象 | 检查 |
|---|---|
| 没有中文简介 | `codex --profile deepseek --strict-config doctor --json`；确认 profile、模型和协议 |
| 网页抓取超时 | 检查 `RESEARCH_PROXY`、直连、VPN 和公司网络拦截 |
| 小红书没有更新 | 检查登录态、`xsec_token`、代理和页面版本变化 |
| 微信没有主动消息 | 检查会话窗口；需要长期主动推送时改用 PushPlus |
| Obsidian 没有按钮 | 切换到阅读视图，启用本地插件并重载仓库 |
| 某些来源空白 | 直接看 `.research/morning-status.json` 和 `.research/logs/`，失败来源不会影响其他来源 |
| 模型拒绝或找不到 provider | 运行 `codex --profile deepseek --strict-config doctor --json`；确认 `wire_api = "responses"` |

任务健康状态也会进入每日自动科研摘要；不要只看页面是否“看起来正常”。
