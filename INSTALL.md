# 安装与运行

本项目由本地 Python 脚本、Obsidian 插件、Codex CLI 和 macOS 定时任务组成。先完成基础安装，再按需启用模型、小红书、微信或手机推送。

## 1. 依赖

| 依赖 | 用途 | 说明 |
|---|---|---|
| macOS | launchd、本机 Vision OCR | 已按 macOS LaunchAgent 方式实现 |
| Python 3.9+ | 采集、整理、问答、知识体系 | 核心脚本不要求额外 Python 包 |
| Codex CLI | 生成中文简介、深读、问答、调研 | 需登录，或配置可用的 Responses API provider |
| Obsidian | 阅读、归档、备注、检索入口 | 仓库本身就是 vault |
| Google Chrome | 小红书、部分前端渲染博客 | 以本机 Chrome 抓取页面 |
| Xcode Command Line Tools | 编译本机 OCR | `xcode-select --install` |
| 网络 | HF、arXiv、官方博客等 | 受限网络可设置 `RESEARCH_PROXY` |

## 2. 获取代码

```sh
git clone https://github.com/ShuoZhangXJTU/PingBear.git ~/Research
cd ~/Research
```

私有资料不会随仓库分发：`.research/`、`日报/`、`论文/`、专题、问答、提案、最佳实践、研究脉络、登录态和生成输出均不提交。

## 3. 安装

先预览安装动作：

```sh
./install.sh --dry-run
```

确认输出后执行：

```sh
./install.sh
```

脚本会：

1. 检查 Python、Codex CLI 和 Chrome；
2. 创建本机运行与阅读目录；
3. 启用本地 Obsidian 插件 `research-archive`；
4. 可选编译本机 OCR；
5. 按 `templates/` 安装 LaunchAgent；
6. 做一次目录和单元测试自检。

随后打开 Obsidian，选择“打开文件夹作为仓库”，指向 `~/Research`。进入“设置 → 第三方插件”，关闭受限模式并启用“科研论文归档”。

## 4. 配置 Codex

### 已登录的 Codex 账户

```sh
codex login
codex exec --skip-git-repo-check -C ~/Research "回答：连接测试"
```

这是推荐方式：不需要将 API Key 写入项目。

### 自定义模型提供商

本项目调用 `codex --profile deepseek`。`deepseek` 只是脚本沿用的 profile 名，不代表模型供应商；它应在 `~/.codex/deepseek.config.toml` 中指向你实际使用的模型。

不要把 API Key 直接放入 `config.toml` 示例、README、`.env.example` 或 Git。推荐存进 macOS 钥匙串：

```sh
security add-generic-password \
  -U \
  -a "$USER" \
  -s research-inbox.codex-api-key \
  -w
```

然后按 [docs/SECURITY.md](docs/SECURITY.md) 的示例，在 `~/.codex/deepseek.config.toml` 中用 `[model_providers.<id>.auth]` 调用 `/usr/bin/security` 读取。当前 Codex 要求 `wire_api = "responses"`；只支持其他协议的服务需要先经过兼容网关。

检查配置但不打印密钥：

```sh
codex --profile deepseek --strict-config doctor --json
```

## 5. 可选配置

### 网络代理

程序读取 `RESEARCH_PROXY`，默认尝试 `http://127.0.0.1:7890`，并保留部分直连或镜像路径。只在本机 shell/launchd 中设置；如果代理地址含有账号密码，不要提交它。

### PushPlus

```sh
python3 scripts/notify.py token
```

程序会用隐藏输入接收 token，写入 `~/.config/research-inbox/config.json`，权限为目录 `0700`、文件 `0600`。不要把 token 放在命令行参数里。

### 小红书

按 [配置/小红书.md](配置/小红书.md) 在本机扫码。登录态保存在 `~/.local/share/research-xhs/`，不进入 Git。临时 `xsec_token` 由程序写入 `.research/xhs/target.json`，文件权限为 `0600`。

### 微信

```sh
python3 scripts/weixin_bridge.py login
```

完成扫码后按 [配置/微信接入.md](配置/微信接入.md) 启用桥接。该接口有会话窗口限制；需要长期主动推送时使用 PushPlus。

### PPT

```sh
./scripts/install_ppt.sh
```

安装 `brainstorm` 和 `ppt-master` 两个 PPT 专用技能。制作 PPT 时先用 `brainstorm` 确定逐页叙事，再用 `ppt-master` 生成可编辑 PPTX。

## 6. 定时任务

`install.sh` 安装的本地任务如下。模板位于 `templates/`，状态和日志位于 `.research/`。

| Label | 作用 | 调度 |
|---|---|---|
| `local.research.morning` | 每日采集、简报和知识体系 | 08:30，另每 15 分钟检查补跑 |
| `local.research.cookbook` | 最佳实践增量更新 | 00:30 |
| `local.research.flywheel` | 观察、提炼、科研提案与健康汇总 | 02:10、06:10 |
| `local.research.settle` | 收敛待归档与沉淀 | 12:10、18:10、22:10 |
| `local.research.settle-sweep` | 补扫收敛遗漏 | 02:40 |
| `local.research.xhs-following` | 小红书关注与收藏 | 09:40、19:40 |
| `local.research.sync` | iCloud 同步 | 09:10、21:10 |
| `local.research.reminders` | 待办同步与风险扫描 | 每 15 分钟 |
| `local.research.push` | PushPlus 推送 | 可选，默认不安装 |

查看状态：

```sh
launchctl print gui/$(id -u)/local.research.morning
python3 scripts/daily_research.py
```

手动立刻跑一次：

```sh
launchctl kickstart -k gui/$(id -u)/local.research.morning
```

暂停任务：

```sh
launchctl bootout gui/$(id -u)/local.research.morning
```

## 7. 首次验证

```sh
# 只抓取并打印调试信息
python3 scripts/research.py collect --date "$(date +%F)"

# 生成当天简报
python3 scripts/morning.py --force

# 搜归档
python3 scripts/library.py search --query "测试"

# 全套测试
python3 -m unittest discover -s tests -v

# 检查当前已跟踪文件是否含高可信度凭据
python3 scripts/secret_scan.py --tracked
```

模型调用可能产生费用或消耗账户额度；自动科研、深读和调研都按配置的 provider 执行。先运行轻量命令确认连接正常，再启用大规模后台任务。

## 8. 常见问题

| 现象 | 处理 |
|---|---|
| 简报没有生成 | 查看 `.research/morning-status.json` 和 `.research/logs/`；优先检查网络、代理和 Codex profile |
| Codex 连不上 | 运行 `codex --profile deepseek --strict-config doctor --json`，检查 provider、`wire_api` 和钥匙串命令 |
| Obsidian 没有按钮 | 切到阅读视图；启用本地插件后重载仓库 |
| 已归档状态不显示 | 在命令面板运行“刷新归档状态” |
| 小红书没更新 | 检查登录态、`xsec_token`、代理和页面改版；重新扫码后运行 `python3 scripts/xhs_check.py` |
| 微信主动消息不来 | 会话窗口可能已过期；先发一条消息，或配置 PushPlus |
| 模型返回格式失败 | 查看 `.research/logs/` 中对应任务；脚本会保留旧产物，不会用坏结果覆盖 |
| 代理导致部分站点卡住 | 调整或清除 `RESEARCH_PROXY`；HF/arXiv 代码包含直连或镜像兜底 |

如果关键步骤失败且本地检查已无法解决，请保留状态文件中的实际错误，不要反复无依据重试。安全边界见 [docs/SECURITY.md](docs/SECURITY.md)，日常功能见 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)。
