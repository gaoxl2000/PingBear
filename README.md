# PingBear · 科研早报

把每天的论文、官方研究和你的个人线索，整理成一套能长期生长的本地科研工作台：筛选简报、笔记归档、单条问答、对话检索、主题知识体系、自动科研、个人评价体系（rubrics）和调研工具。

项目运行在自己的电脑上，数据写成 Obsidian 可直接打开的 Markdown。模型调用由本机 Codex CLI 发起；私人归档、对话、提案、研究产物和登录态不进入产品 Git。

## 能做什么

- **每日来源**：Hugging Face Daily Papers、小红书 Tabris（逐张截图找原论文）、公司官方研究发布、GitHub 热门、小红书关注/收藏、自己贴的链接。
- **可操作简报**：每条有中文通俗简介、问答、备注、归档；论文链接直达题目和 PDF。
- **归档知识体系**：按真实论文名和主题归档；自动生成费曼式 takeaways、专题页、方法分歧和最佳实践 cookbook。
- **找与问**：按题目做 BM25 + 标题匹配；对全部归档做带引用的检索式问答。
- **自动科研**：从主动信号和归档证据中形成提案，维护持续生长的研究脉络，而不是每天重复罗列旧论文。
- **独立 Rubrics 模块**：按具体情境积累个人评价体系；可单独挂载/取消挂载，复杂任务可加载执行阶段卡。
- **调研与洞察**：多轮论文调研、六阶段业界洞察、证据依赖和局部重做。
- **输入通道**：Obsidian、手贴链接、微信转发、`hhh` 灵感、`nnn` 待办、PushPlus 主动推送。
- **PPT 工作流**：`brainstorm` 先定逐页叙事，`ppt-master` 再生成可编辑 PPTX。

## 从 GitHub 安装

要求：macOS、Python 3.9+、Codex CLI、Obsidian、Google Chrome 和 Xcode Command Line Tools。

```sh
git clone https://github.com/ShuoZhangXJTU/PingBear.git ~/Research
cd ~/Research

# 先查看操作，不改系统
./install.sh --dry-run

# 确认后安装 Obsidian 插件、本机 OCR 和定时任务
./install.sh
```

然后用 Obsidian 打开 `~/Research`，到“设置 → 第三方插件”关闭受限模式，并启用“科研论文归档”。如果按钮不显示，先切到阅读视图或重启一次仓库。

新克隆只包含代码和模板；`日报/`、`论文/`、`问答/`、`提案/`、登录态等私人内容会在本机生成并被 Git 忽略。

## 先配置模型，再启动

最安全的方式是复用 Codex 登录态：

```sh
codex login
codex exec --skip-git-repo-check -C ~/Research "回答：连接测试"
```

如果要接自定义模型，不要在仓库中写 API Key。把 Key 放进 macOS 钥匙串，再让 Codex 通过配置中的 `auth.command` 读取。本项目的脚本调用名为 `deepseek` 的 Codex profile；这只是配置名，可以指向任何兼容 Responses API 的模型。

完整的安全配置和字段说明见 [docs/SECURITY.md](docs/SECURITY.md)：

- Key 的钥匙串写入与读取；
- `~/.codex/deepseek.config.toml` 的不含密钥示例；
- PushPlus、小红书、微信和代理的权限与轮换方法；
- 提交前的密钥扫描命令。

## 日常使用

打开 `今日简报` 阅读当天内容。每个条目通常有“提问”“加备注”“归档”三个按钮；归档后系统会补做深读并更新相关主题。

- **自己贴链接**：一行一个放进 `收件箱/我的链接.md`，运行 `python3 scripts/inbox.py process --limit 10`，或等下一次简报自动处理。
- **微信转发内容**：转发链接会进入“我的链接”；`hhh ...` 记灵感；`nnn ...` 记待办。
- **找某篇论文**：在 Obsidian 命令面板搜“搜论文（按题目）”，或运行 `python3 scripts/search.py "关键词"`。
- **问全部归档**：在命令面板搜“归档问答”，或运行 `python3 scripts/library.py ask --question "你的问题"`。
- **看知识体系**：进入 `专题/`、`最佳实践/`、`研究脉络/` 和 `索引/`。你的手写备注始终保留在生成内容之前。

更完整的逐功能说明见 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)。

## 常用命令

```sh
# 立即刷新今天的简报
python3 scripts/morning.py --force

# 处理自己的链接
python3 scripts/inbox.py process --limit 10

# 深读与重建知识体系
python3 scripts/knowledge.py deepen --limit 3
python3 scripts/knowledge.py rebuild

# 搜归档 / 问归档
python3 scripts/library.py search --query "harness reward"
python3 scripts/library.py ask --question "这些方法的差别是什么？"

# 自动科研、研究主线、最佳实践
python3 scripts/proposal.py --limit 6
python3 scripts/research_lineage.py update
python3 scripts/cookbook.py update

# 联网调研与业界洞察
python3 scripts/survey.py "你的调研问题"
python3 scripts/industry.py "你的主题"

# rubrics 适用上下文
python3 -B rubrics/src/bridge.py --snapshot \
  '{"channel":"cli","project":"research","complexity":"complex"}'

# 可选：安装 PPT 两阶段工作流
./scripts/install_ppt.sh
```

小红书、微信和 PushPlus 都需要单独授权或扫码，配置方法及排障分别见 [配置/小红书.md](配置/小红书.md)、[配置/微信接入.md](配置/微信接入.md) 和 [docs/SECURITY.md](docs/SECURITY.md)。

## 自动任务

`./install.sh` 会按模板安装：

| 任务 | 主要作用 | 默认时间 |
|---|---|---|
| `morning` | 采集、生成简报、更新知识体系和页面 | 08:30，并每 15 分钟检查补跑 |
| `cookbook` | 增量更新最佳实践手册 | 00:30 |
| `flywheel` | 观察、提炼、科研提案与健康汇总 | 02:10、06:10 |
| `settle` / `settle-sweep` | 收敛待归档与沉淀 | 12:10、18:10、22:10；02:40 补扫 |
| `xhs-following` | 小红书关注与收藏 | 09:40、19:40 |
| `sync` | iCloud 同步 | 09:10、21:10 |
| `reminders` | 待办同步与风险检查 | 每 15 分钟 |
| `push`（可选） | PushPlus 手机推送 | 按模板配置 |

运行状态与日志保存在本机 `.research/`。失败来源不会阻断其他来源；日报和每日自动科研摘要会显示失败信息。电脑必须开机、登录并联网，休眠或关机期间无法执行。

## 测试与安全

```sh
python3 -m unittest discover -s tests -v

# 不要提交 API Key、cookie 或会话 token
python3 scripts/secret_scan.py --tracked
python3 scripts/secret_scan.py --staged
python3 scripts/secret_scan.py --history
```

扫描器只显示文件/提交、行号和命中类型，不输出密钥原值。如果发现曾经泄漏过的凭据，请先在服务商处撤销并重新生成；删除文件不会使已泄漏的旧凭据失效。

## 文档

- [INSTALL.md](INSTALL.md)：完整安装、定时任务和故障处理
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md)：功能与日常操作
- [docs/SECURITY.md](docs/SECURITY.md)：模型 Key、推送 token、登录态和隐私边界
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：系统结构
- [docs/PACKAGING.md](docs/PACKAGING.md)：后续产品化拆分
- [rubrics/README.md](rubrics/README.md)：评价体系模块

## License

MIT，见 [LICENSE](LICENSE)。
