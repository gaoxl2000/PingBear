#!/usr/bin/env python3
"""统一模型适配层：OpenCode CLI 替代 Codex（Windows 迁移阶段 2）。

所有生成都走 `opencode run`：
- prompt 经 stdin 传入（微信通道可达 10 万字符，远超 Windows 命令行长度上限）；
- `--format json` 事件流抽取正文（逐行跳过插件横幅等非 JSON 行）；
- `--archived` 让脚本会话不进会话列表；`--agent brief` 用项目级只读 agent 禁全部工具；
- cwd 固定在仓库根，保证 .opencode/agents/brief.md 被发现（与原 codex -C ROOT 行为对齐）。

模型默认 alibaba-cn/qwen4-max（复用本机 OpenCode 已登录 provider）。
可用环境变量 RESEARCH_MODEL 或 .research/llm.json 覆盖：
  {"model": "alibaba-cn/qwen4-max",
   "routes": {"daily_brief": "alibaba-cn/qwen3.8-flash"},
   "fallback": "alibaba-cn/qwen3.8-max"}
routes 按任务名路由（对应 auto-router 角色表的脚本层等价物），fallback 在最后一次
重试时启用。交互式会话仍可直接使用 auto-router skill 本身。

本模块只依赖标准库，rubrics 等独立模块也可经 sys.path 引入。
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / '.research' / 'llm.json'
DEFAULT_MODEL = 'alibaba-cn/qwen4-max'
AGENT = 'brief'
TZ = ZoneInfo('Asia/Shanghai')
# 生成专用干净工作目录（仓库外）：避免仓库 AGENTS.md 的研究流程指令注入，
# 污染"只按资料输出 JSON"的生成任务。brief agent 同步一份到此目录供发现。
WORKDIR = Path.home() / '.local' / 'share' / 'research-llm'


def _workdir():
    agent_dir = WORKDIR / '.opencode' / 'agents'
    agent_dir.mkdir(parents=True, exist_ok=True)
    src = ROOT / '.opencode' / 'agents' / 'brief.md'
    dst = agent_dir / 'brief.md'
    if src.exists() and (not dst.exists() or src.read_bytes() != dst.read_bytes()):
        dst.write_bytes(src.read_bytes())
    return WORKDIR


def _config():
    try:
        return json.loads(CONFIG.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def resolve_model(task=None):
    cfg = _config()
    if task and (cfg.get('routes') or {}).get(task):
        return cfg['routes'][task]
    return cfg.get('model') or os.environ.get('RESEARCH_MODEL') or DEFAULT_MODEL


def opencode_bin():
    found = shutil.which('opencode')
    if not found:
        raise RuntimeError('找不到 opencode CLI：请先安装并登录 OpenCode（opencode.ai）')
    return found


def _invoke(prompt, model, timeout, log, title):
    """跑一次 opencode run，返回正文文本；过程与失败原因写日志。"""
    command = [opencode_bin(), 'run', '--format', 'json', '--archived',
               '--agent', AGENT, '--title', title]
    if model:
        command += ['--model', model]
    log.write('命令: ' + ' '.join(command) + '\n')
    log.write('prompt 开头: ' + prompt[:200].replace('\n', ' ') + '\n')
    try:
        result = subprocess.run(command, input=prompt, text=True, encoding='utf-8',
                                capture_output=True, timeout=timeout, cwd=str(_workdir()))
    except subprocess.TimeoutExpired:
        log.write(f'超时（{timeout}s）\n')
        raise RuntimeError(f'opencode run 超时（{timeout}s）')
    parts, order, errors = {}, [], []
    for line in (result.stdout or '').splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue  # 插件横幅等非 JSON 行
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get('type')
        if kind == 'text':
            part = event.get('part') or {}
            pid = part.get('id') or f'anon-{len(order)}'
            text = part.get('text') or ''
            if pid in parts:
                # 事件可能是同一 part 的累积快照，也可能是增量片段：
                # 新文本包含旧文本则取最新快照，否则按增量拼接。
                prev = parts[pid]
                parts[pid] = text if text.startswith(prev) else prev + text
            else:
                parts[pid] = text
                order.append(pid)
        elif kind == 'error':
            errors.append(json.dumps(event, ensure_ascii=False)[:500])
    reply = ''.join(parts[pid] for pid in order)
    log.write(f'退出码 {result.returncode}；正文 {len(reply)} 字符；错误事件 {len(errors)} 条\n')
    if result.stderr:
        log.write('stderr 尾部: ' + result.stderr[-2000:] + '\n')
    if errors:
        log.write('错误事件: ' + ' | '.join(errors) + '\n')
    if result.returncode:
        raise RuntimeError(f'opencode run 退出码 {result.returncode}：' + (result.stderr or '')[-400:])
    if not reply.strip():
        raise RuntimeError('opencode run 没有文本输出' + ('；' + ' | '.join(errors) if errors else ''))
    return reply


def run_text(prompt, out_path, log_path, timeout=900, attempts=2, task=None):
    """纯文本生成（微信问答等）。写 out_path 并返回文本。"""
    out_path, log_path = Path(out_path), Path(log_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    model = resolve_model(task)
    title = 'pingbear-' + (task or out_path.stem)
    reason = ''
    for attempt in range(1, attempts + 1):
        use_model = model
        if attempt == attempts and _config().get('fallback'):
            use_model = _config()['fallback']
        if out_path.exists():
            out_path.unlink()
        with log_path.open('a', encoding='utf-8') as log:
            log.write(f'\n===== 第 {attempt}/{attempts} 次调用 model={use_model} '
                      f'{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S} =====\n')
            try:
                reply = _invoke(prompt, use_model, timeout, log, title)
                out_path.write_text(reply, encoding='utf-8')
                return reply
            except Exception as error:
                reason = f'{type(error).__name__}: {error}'
                log.write('失败: ' + reason + '\n')
        if attempt < attempts:
            wait = 60 * attempt
            print(f'模型生成失败（{reason}），{wait} 秒后重试（第 {attempt + 1}/{attempts} 次）', flush=True)
            time.sleep(wait)
    raise RuntimeError(f'模型生成失败（{reason}，已重试 {attempts} 次），详见 ' + str(log_path))


def run_json(prompt, payload, schema_object, out_path, log_path, timeout=1800, attempts=3, task=None):
    """结构化 JSON 生成。OpenCode 无原生 output-schema：schema 写进 prompt，
    输出经 load_json_tolerant 容错解析；失败重试与原 codex_json 语义一致。"""
    out_path, log_path = Path(out_path), Path(log_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path = out_path.with_suffix('.schema.json')
    schema_path.write_text(json.dumps(schema_object, ensure_ascii=False, indent=2), encoding='utf-8')
    text = (prompt + json.dumps(payload, ensure_ascii=False)
            + '\n\n输出要求：只输出一个符合下面 JSON Schema 的 JSON 对象，'
              '不要解释、不要代码块、不要任何额外文本：\n'
            + json.dumps(schema_object, ensure_ascii=False))
    model = resolve_model(task)
    title = 'pingbear-' + (task or out_path.stem)
    reason = ''
    for attempt in range(1, attempts + 1):
        use_model = model
        if attempt == attempts and _config().get('fallback'):
            use_model = _config()['fallback']
        if out_path.exists():
            out_path.unlink()
        with log_path.open('a', encoding='utf-8') as log:
            log.write(f'\n===== 第 {attempt}/{attempts} 次调用 model={use_model} '
                      f'{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S} =====\n')
            try:
                reply = _invoke(text, use_model, timeout, log, title)
                out_path.write_text(reply, encoding='utf-8')
                return load_json_tolerant(out_path)
            except Exception as error:
                reason = f'{type(error).__name__}: {error}'
                log.write('失败: ' + reason + '\n')
        if attempt < attempts:
            wait = 60 * attempt
            print(f'模型生成失败（{reason}），{wait} 秒后重试（第 {attempt + 1}/{attempts} 次）', flush=True)
            time.sleep(wait)
    raise RuntimeError(f'模型生成失败（{reason}，已重试 {attempts} 次），详见 ' + str(log_path))


def load_json_tolerant(path):
    """模型偶尔会在 JSON 前后加解释或代码块，这里做一次容错提取。"""
    text = Path(path).read_text(encoding='utf-8')

    def parse(value):
        try:
            return json.loads(value)
        except ValueError:
            # 偶发结构错误：在 risks 字符串结束后多写一个 ]，随后直接接 tags。
            repaired = value.replace('"],"tags"', '","tags"').replace('"], "tags"', '", "tags"')
            if repaired != value:
                return json.loads(repaired)
            raise

    try:
        return parse(text)
    except ValueError:
        pass
    for block in reversed(re.findall(r'```(?:json)?\s*(.*?)```', text, re.S)):
        try:
            return parse(block)
        except ValueError:
            continue
    # 从前往后找第一个配平的 JSON 对象：模型偶尔在 JSON 前后加说明文字，
    # 倒序扫描会命中 JSON 内部的最后一个子对象（历史 bug），必须正序。
    for start in range(len(text)):
        if text[start] != '{':
            continue
        depth, quoted, escaped = 0, False, False
        for index in range(start, len(text)):
            char = text[index]
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
                continue
            if char == '"':
                quoted = True
            elif char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    try:
                        return parse(text[start:index + 1])
                    except ValueError:
                        break
    raise RuntimeError('模型输出不是 JSON: ' + str(path))
