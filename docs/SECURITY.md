# 凭据与隐私配置

这个项目把私人知识库和产品代码放在同一个 Obsidian vault 里，但两者的 Git 边界必须严格分开。私人内容留在本机；仓库只保存代码、配置模板和非敏感说明。

## 三条硬规则

1. 不把 API Key、PushPlus token、微信凭据、小红书 cookie 或会话 token 发到聊天、Issue、提交记录和日志里。
2. 不要把真实值写进 `config.toml` 示例、Markdown、`.env.example`、shell 命令参数或截图。
3. 已经出现在聊天记录、截图或 Git 历史中的凭据，应当作已经泄漏：先到服务商后台撤销并重新生成，再清理文件。仅删除代码中的一行不能收回已经泄漏的旧值。

`.gitignore` 已排除运行数据、私人研究输出和常见凭据文件。但忽略规则不能清除已经提交过的内容，所以提交前必须运行扫描。

## Codex 模型配置

### 最简单：使用 Codex 登录态

```sh
codex login
codex exec --skip-git-repo-check -C ~/Research "回答：连接测试"
```

这种方式不需要在仓库里保存 API Key。本项目脚本调用的是名为 `deepseek` 的 Codex profile；该名字只是脚本沿用的配置名，不代表供应商。若你使用标准登录态，可在本机 `~/.codex/deepseek.config.toml` 里只覆盖需要的模型设置；也可以沿用已经验证可正常工作的 profile 名。

### 自定义 Responses API 提供商

不要把长期 API Key 直接写进 `~/.codex/config.toml` 的 `experimental_bearer_token`。在 macOS 上，优先存进钥匙串：

```sh
security add-generic-password \
  -U \
  -a "$USER" \
  -s research-inbox.codex-api-key \
  -w
```

最后单独出现的 `-w` 会交互式提示输入密码，不把 Key 放进命令参数。随后把下面内容放入本机 `~/.codex/deepseek.config.toml`，并将 `REPLACE_WITH_YOUR_MAC_USERNAME` 换成你自己的 macOS 用户名（不是 GitHub 用户名）：

```toml
model = "your-model-name"
model_provider = "my-provider"

[model_providers.my-provider]
name = "My Provider"
base_url = "https://provider.example/v1"
wire_api = "responses"

[model_providers.my-provider.auth]
command = "/usr/bin/security"
args = [
  "find-generic-password",
  "-s", "research-inbox.codex-api-key",
  "-a", "REPLACE_WITH_YOUR_MAC_USERNAME",
  "-w",
]
```

这里的几个边界很重要：

- `auth.command` 会真正执行一个本机命令；只配置你信任的提供方。
- 当前 Codex 需要 `wire_api = "responses"`。如果第三方服务只支持 Anthropic Messages 或其他协议，需要通过兼容 Responses API 的网关适配，不能靠改一个配置名互通。
- 使用 `auth` 读取钥匙串时，不需要在仓库或 `.env.example` 里再放模型 Key。
- 修改后先运行 `codex --profile deepseek --strict-config doctor --json`。它只检查配置，不会打印密钥。
- 官方配置参考：<https://developers.openai.com/codex/config-reference/>。本机已用 Codex CLI 0.162.1 验证上述 `auth.command` / `auth.args` 配置能被严格模式接受；如果读取在线文档受限，可同时使用本地 `codex --strict-config doctor --json` 验证当前版本。

## PushPlus

不要使用命令行参数直接传 token。项目现在会从环境变量或隐藏输入读取：

```sh
read -s PUSHPLUS_TOKEN
export PUSHPLUS_TOKEN
python3 scripts/notify.py token
unset PUSHPLUS_TOKEN
```

也可以直接运行 `python3 scripts/notify.py token`，按提示输入，屏幕不会回显。程序把值写到本机 `~/.config/research-inbox/config.json`，并设置目录权限 `0700`、文件权限 `0600`。这个文件不在 Git 仓库内。

## 小红书

网页登录态保存在 `~/.local/share/research-xhs/`，不进入 Git。主页或笔记的临时 `xsec_token` 只应保存在本机 `.research/xhs/target.json`，程序保存时会把文件权限设为 `0600`；源代码中的默认值为空。

如果 token 曾进入公开仓库、截图或聊天记录，请在小红书重新扫码登录以刷新会话，再继续抓取。刷新后运行：

```sh
python3 scripts/xhs_check.py
```

## 微信

微信扫码后的凭据保存在 `~/.local/share/research-weixin/`，目录 `0700`、凭据文件 `0600`。日志和状态输出不会主动打印 token。重新绑定：

```sh
python3 scripts/weixin_bridge.py login
```

## 代理

程序读取 `RESEARCH_PROXY`，默认尝试 `http://127.0.0.1:7890`，并保留部分直连兜底。若代理 URL 本身包含用户名和密码，只把它放在本机环境变量里，不要写进仓库。

## 提交前安全检查

```sh
# 检查当前已跟踪文件
python3 scripts/secret_scan.py --tracked

# 只检查准备暂存的内容
git add <明确列出的产品文件>
python3 scripts/secret_scan.py --staged

# 检查所有历史提交新增过的内容（可能报告已轮换的旧令牌）
python3 scripts/secret_scan.py --history
```

扫描器只输出“路径/提交、行号、类别、长度与熵”，不会输出匹配到的原值。发现命中时，先确认并轮换真凭据，再脱敏、审查差异，最后提交。不要用 `git add .` 代替人工检查。

## 私人内容边界

以下目录默认留在本机，不应作为通用产品代码提交：

- 日报、论文、专题、问答、索引、附件、收件箱
- 最佳实践、灵感、提案、研究脉络
- 业界洞察、产品演示与研究材料
- `.research/`、登录态、缓存、日志、构建输出

如果仓库此前已经跟踪了私人产物，后续不要把新的私人文件重新加入暂存区。清理已有历史属于独立的破坏性操作，应先备份并确认是否需要改写远程历史。
