#!/usr/bin/env python3
"""Maintain an evolving research lineage for real-time multimodal vision.

The lineage is intentionally not a paper list. It records conceptual moves:
old default -> new understanding -> method -> boundary -> unresolved question.
New papers are folded in incrementally; old steps are revised with history rather
than replaced.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import knowledge
import research

ROOT = research.ROOT
STATE = ROOT / '.research/research-lineage/realtime-multimodal-vision.json'
OUT = ROOT / '研究脉络/实时多模态视觉.md'
TZ = ZoneInfo('Asia/Shanghai')
START, END = '<!-- lineage:start -->', '<!-- lineage:end -->'

LINEAGES = [
    {
        'id': 'visual-evidence',
        'title': '从读字到读取有关系的视觉证据',
        'baseline': '把画面先 OCR 成文字或整页塞给 VLM，再用文本检索回答。',
        'proposal_titles': ['OCR、版面图与 VLM 的按题路由', '多区域视觉证据连接与按需裁剪'],
    },
    {
        'id': 'screen-action',
        'title': '从找控件到完成屏幕动作',
        'baseline': '用像素 grounding 找控件，点完或输入完就认为任务完成。',
        'proposal_titles': ['控件树优先的混合 GUI 视觉定位', '语言分割补足框定位的像素级操作',
            '动作后置条件的视觉核验与恢复'],
    },
    {
        'id': 'visual-state',
        'title': '从单帧回答到持续视觉状态',
        'baseline': '每轮重新看当前画面，依赖聊天转录解释“这个/刚才那个”。',
        'proposal_titles': ['跨帧目标身份与指代缓存', '任务工作区式的跨轮视觉记忆',
            '视觉任务进度板驱动主动提醒'],
    },
    {
        'id': 'active-vision',
        'title': '从被动看图到主动获取证据',
        'baseline': '看不清也直接回答，或固定上传高分辨率画面和更多帧。',
        'proposal_titles': ['按证据缺口选择补拍、缩放还是追问', '视觉证据充分性证书与按需看图'],
    },
    {
        'id': 'causal-spatial',
        'title': '从当前像素到动作后果和空间结构',
        'baseline': '让 VLM 从单张 RGB 同时猜当前状态、动作后果和前后远近。',
        'proposal_titles': ['动作条件下的视觉未来状态用于规划', '多视角与深度几何替代单图空间猜测',
            '语音与画面冲突时的说话人和指代归属'],
    },
    {
        'id': 'evaluation-deploy',
        'title': '从总分和原始视频上传到可归因、可部署',
        'baseline': '用视觉 benchmark 总分和平均延迟替用户任务成败、视觉依赖与成本。',
        'proposal_titles': ['视觉依赖反事实评测台', '端云按任务传输视觉证据'],
    },
]

VISUAL_TERMS = [
    '视觉', '图像', '视频', '画面', '截图', '摄像头', '眼睛', '手势', '空间',
    'visual', 'vision', 'image', 'video', 'camera', 'screenshot', 'ocr', 'grounding',
    'segmentation', 'detection', 'tracking', 'depth', 'geometry', 'vlm', 'vla',
    'document', 'table', 'chart', 'gui', 'screen', 'world model',
]


def load_state():
    return research.load(STATE) if STATE.exists() else None


def save_state(state):
    research.replace(STATE, state)


def relevant_notes():
    rows = []
    for note in knowledge.archived_notes():
        text = (note['title'] + ' ' + note['summary'] + ' ' + ' '.join(note['tags'])).casefold()
        if any(term.casefold() in text for term in VISUAL_TERMS):
            rows.append(note)
    rows.sort(key=lambda note: (note.get('date') or '', note['title']), reverse=True)
    return rows


def latest_visual_proposals(preferred='2026-11-16'):
    wanted = {title for spec in LINEAGES for title in spec['proposal_titles']}
    preferred_path = ROOT / '.research/proposals' / f'{preferred}.json'
    candidates = [preferred_path] + sorted((ROOT / '.research/proposals').glob('2*.json'), reverse=True)
    seen = set()
    for path in candidates:
        if path in seen or not path.exists():
            continue
        seen.add(path)
        try:
            items = research.load(path).get('proposals', [])
        except (OSError, ValueError):
            continue
        if items and (any(item.get('title') in wanted for item in items) or
                any(item.get('focus_angle') for item in items)):
            return path.stem, items
    return None, []


def _step_from_proposal(proposal, lineage, number):
    return {
        'id': f"{lineage['id']}-S{number}",
        'date': proposal.get('date') or '',
        'kind': 'research-candidate',
        'status': 'active',
        'title': proposal.get('title', ''),
        'from': lineage['baseline'],
        'to': proposal.get('hypothesis', ''),
        'visual_role': proposal.get('focus_angle', ''),
        'method': proposal.get('method', ''),
        'metric': proposal.get('metric', ''),
        'boundary': proposal.get('falsify', ''),
        'open_question': proposal.get('risks', ''),
        'evidence': proposal.get('evidence', []),
        'proposal_file': f'提案/{proposal.get("date", "")}.md',
        'revision_of': '',
    }


def seed():
    """Seed six problem lineages from the first visual research batch."""
    date, proposals = latest_visual_proposals()
    if not proposals:
        raise RuntimeError('找不到可作为种子的视觉提案')
    by_title = {item.get('title'): dict(item, date=date) for item in proposals}
    used = set()
    lineages = []
    evidence_titles = set()
    for spec in LINEAGES:
        steps = []
        for title in spec['proposal_titles']:
            proposal = by_title.get(title)
            if not proposal:
                continue
            used.add(title)
            steps.append(_step_from_proposal(proposal, spec, len(steps) + 1))
            evidence_titles.update(proposal.get('evidence', []))
        if steps:
            lineages.append({'id': spec['id'], 'title': spec['title'], 'baseline': spec['baseline'],
                'steps': steps, 'open_questions': []})
    leftovers = [item for title, item in by_title.items() if title not in used]
    if leftovers:
        spec = {'id': 'emerging-questions', 'title': '新出现的问题与方法',
            'baseline': '尚未被已有主线解释的视觉交互问题。'}
        lineages.append({'id': spec['id'], 'title': spec['title'], 'baseline': spec['baseline'],
            'steps': [_step_from_proposal(item, spec, i) for i, item in enumerate(leftovers, 1)],
            'open_questions': []})
        for item in leftovers:
            evidence_titles.update(item.get('evidence', []))
    all_relevant = relevant_notes()
    state = {
        'version': 1,
        'id': 'realtime-multimodal-vision',
        'title': '实时多模态视觉',
        'thesis': '实时交互里，视觉的价值不是“多看一眼”，而是在正确时机把像素变成可核对、可执行、可恢复的证据。',
        'created_at': dt.datetime.now(TZ).isoformat(),
        'updated_at': dt.datetime.now(TZ).isoformat(),
        'seed_proposal_date': date,
        'processed_note_ids': sorted(note['id'] for note in all_relevant),
        'lineages': lineages,
        'cross_cutting': [
            {'id': 'X1', 'title': '视觉必要性', 'statement': '每个视觉方法都要说明非视觉或更简单视觉基线为什么不够。'},
            {'id': 'X2', 'title': '证据与动作闭包', 'statement': '视觉输出必须落到答案、澄清、UI 动作、主动提醒或结果核验。'},
            {'id': 'X3', 'title': '错误恢复', 'statement': '看不清、看错和动作失败要能被发现，并有补拍、回退或追问退出。'},
            {'id': 'X4', 'title': '成本与责任', 'statement': '同时报告成功率、错误类型、时延、视觉 token/带宽、隐私和责任边界。'},
        ],
        'history': [{'date': dt.datetime.now(TZ).date().isoformat(), 'event': 'seed',
            'note': f'从 {date} 的 {len(proposals)} 条视觉提案初始化 {len(lineages)} 条研究主线。'}],
    }
    save_state(state)
    render(state)
    return state


def lineage_summary(state, max_steps=3):
    rows = []
    for lineage in state.get('lineages', []):
        active = [step for step in lineage.get('steps', []) if step.get('status') != 'superseded']
        rows.append({
            'id': lineage['id'], 'title': lineage['title'],
            'baseline': lineage.get('baseline', ''),
            'latest': [{'title': step.get('title'), 'to': step.get('to'), 'open_question': step.get('open_question')}
                for step in active[-max_steps:]],
        })
    return rows


DELTA_SCHEMA = {
    'type': 'object',
    'properties': {'deltas': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'lineage_id': {'type': 'string'},
        'new_lineage_title': {'type': 'string'},
        'step_title': {'type': 'string'},
        'from': {'type': 'string'},
        'to': {'type': 'string'},
        'visual_role': {'type': 'string'},
        'method': {'type': 'string'},
        'metric': {'type': 'string'},
        'boundary': {'type': 'string'},
        'open_question': {'type': 'string'},
        'change_type': {'type': 'string', 'enum': ['extends', 'conflicts', 'supersedes', 'evaluation', 'deployment']},
        'evidence': {'type': 'array', 'items': {'type': 'string'}},
    }, 'required': ['lineage_id', 'new_lineage_title', 'step_title', 'from', 'to', 'visual_role',
        'method', 'metric', 'boundary', 'open_question', 'change_type', 'evidence'],
        'additionalProperties': False}}},
    'required': ['deltas'], 'additionalProperties': False,
}


def update(limit=8, date=None):
    state = load_state() or seed()
    processed = set(state.get('processed_note_ids') or [])
    fresh = [note for note in relevant_notes() if note['id'] not in processed]
    fresh.sort(key=lambda note: (note.get('date') or '', note['title']), reverse=False)
    if not fresh:
        render(state)
        print('研究脉络没有新论文可并入')
        return state
    batch = fresh[:limit]
    prompt = '''你在维护一张“实时多模态视觉”的长期研究脉络。它不是论文清单，也不是每天重列提案。

已有主线摘要：
__LINEAGES__

从下面新增论文中，只抽取真正改变理解的“概念推进”。每条 delta 必须说明：
- 原来大家默认怎么理解/怎么做（from）
- 新证据把它推进或推翻到什么程度（to）
- 视觉到底解决了哪个用户问题（visual_role）
- 可用方法、验证指标、适用边界和未解问题
- change_type：extends/conflicts/supersedes/evaluation/deployment

规则：
1. 不要把单篇论文摘要换个说法；没有真实概念推进就输出空 deltas。
2. 能接到已有主线的填 lineage_id；接不上才新建 new_lineage_title。
3. 新材料与已有结论冲突时，必须写 conflicts 或 supersedes，并在 boundary 里写双方条件和证据差异，不能抹平。
4. evidence 只能填输入论文的标题原文。
5. 使用面向同行也面向高中生都能懂的表达，避免术语堆砌。
只输出 JSON。
'''
    titles = {note['title'] for note in batch}
    payload = {
        'lineages': lineage_summary(state),
        'papers': [{'title': note['title'], 'summary': note['summary'], 'tags': note['tags'],
            'takeaways': knowledge_paragraph(note)} for note in batch],
    }
    data = knowledge.codex_json(prompt.replace('__LINEAGES__', json.dumps(lineage_summary(state), ensure_ascii=False)),
        payload, DELTA_SCHEMA, ROOT / '.research/research-lineage/update.json',
        ROOT / '.research/logs/research-lineage.log', timeout=3600)
    added = 0
    by_id = {lineage['id']: lineage for lineage in state['lineages']}
    for delta in data.get('deltas', []):
        evidence = [title for title in delta.get('evidence', []) if title in titles]
        if not evidence:
            continue
        lineage = by_id.get(delta.get('lineage_id'))
        if not lineage:
            title = (delta.get('new_lineage_title') or '新出现的研究主线').strip()
            lineage = {'id': 'L-' + re.sub(r'\W+', '-', title).strip('-')[:30], 'title': title,
                'baseline': delta.get('from') or '此前没有明确处理这条问题。', 'steps': [], 'open_questions': []}
            if lineage['id'] in by_id:
                lineage['id'] += '-' + str(len(state['lineages']) + 1)
            state['lineages'].append(lineage)
            by_id[lineage['id']] = lineage
        number = len(lineage['steps']) + 1
        key = re.sub(r'\W+', '', (delta.get('from', '') + delta.get('to', '') + evidence[0]))[:80]
        if any(re.sub(r'\W+', '', (step.get('from', '') + step.get('to', '') +
                (step.get('evidence') or [''])[0]))[:80] == key for step in lineage['steps']):
            continue
        step = {
            'id': f"{lineage['id']}-S{number}",
            'date': date or dt.datetime.now(TZ).date().isoformat(),
            'kind': 'evidence-update',
            'status': 'active' if delta.get('change_type') not in ('conflicts', 'supersedes') else delta.get('change_type'),
            'title': delta.get('step_title', ''),
            'from': delta.get('from', ''),
            'to': delta.get('to', ''),
            'visual_role': delta.get('visual_role', ''),
            'method': delta.get('method', ''),
            'metric': delta.get('metric', ''),
            'boundary': delta.get('boundary', ''),
            'open_question': delta.get('open_question', ''),
            'evidence': evidence,
            'change_type': delta.get('change_type', 'extends'),
            'revision_of': '',
        }
        lineage['steps'].append(step)
        added += 1
    state['processed_note_ids'] = sorted(processed | {note['id'] for note in batch})
    state['updated_at'] = dt.datetime.now(TZ).isoformat()
    state['history'].append({
        'date': date or dt.datetime.now(TZ).date().isoformat(),
        'event': 'ingest',
        'note': f'检查 {len(batch)} 篇，形成 {added} 条概念推进。',
        'papers': [note['title'] for note in batch],
    })
    save_state(state)
    render(state)
    print(f'研究脉络并入 {len(batch)} 篇，形成 {added} 条推进')
    return state


def knowledge_paragraph(note):
    body = note['body']
    if knowledge.MARK_START in body:
        body = body.split(knowledge.MARK_START, 1)[1].split(knowledge.MARK_END, 1)[0]
    return re.sub(r'<!--.*?-->', ' ', body, flags=re.S).strip()[:5000]


def short(value, limit=120):
    value = ' '.join(str(value or '').split())
    return value if len(value) <= limit else value[:limit - 1] + '…'


def render(state=None):
    state = state or load_state() or seed()
    lines = [START, f'# {state["title"]}研究脉络', '',
        '> 这不是每日提案清单，而是一张持续生长的研究地图：记录问题如何被重新定义、方法为何替换、哪些结论被补充或被推翻。',
        '', '## 当前总判断', '', state.get('thesis', ''), '']
    lines += ['## 一页总览', '', '| 主线 | 旧默认 | 当前最远推进 | 当前缺口 |', '|---|---|---|---|']
    for lineage in state.get('lineages', []):
        steps = [step for step in lineage.get('steps', []) if step.get('status') != 'superseded']
        latest = steps[-1] if steps else {}
        lines.append(f"| {lineage['title']} | {short(lineage.get('baseline'), 70)} | "
            f"{short(latest.get('to'), 90)} | {short(latest.get('open_question'), 80)} |")
    lines.append('')
    for lineage in state.get('lineages', []):
        lines += [f"## {lineage['id']} · {lineage['title']}", '',
            f"**旧默认**：{lineage.get('baseline', '')}", '']
        for index, step in enumerate(lineage.get('steps', []), 1):
            marker = {'superseded': '已推翻', 'conflicts': '有冲突'}.get(step.get('status'), '研究节点')
            lines += [f"### {index}. {step.get('title') or step.get('to') or '视觉证据更新'}  `{marker}`", '',
                f"- **从**：{step.get('from', '')}",
                f"- **到**：{step.get('to', '')}",
                f"- **视觉解决什么**：{step.get('visual_role', '')}",
                f"- **做法**：{step.get('method', '')}",
                f"- **怎么验证**：{step.get('metric', '') or '尚未记录'}",
                f"- **边界 / 判负**：{step.get('boundary', '') or '尚未验证'}",
                f"- **下一步疑问**：{step.get('open_question', '') or '待补充'}",
                f"- **证据**：{' · '.join(step.get('evidence', [])) or '待补'}"]
            if step.get('proposal_file'):
                lines.append(f"- **提案来源**：[[{step['proposal_file'].removesuffix('.md')}|{step['proposal_file']}]]")
            lines.append('')
    lines += ['## 横向约束', '']
    for item in state.get('cross_cutting', []):
        lines.append(f"- **{item['title']}**：{item['statement']}")
    lines += ['', '## 近期生长记录', '']
    for item in state.get('history', [])[-10:]:
        lines.append(f"- {item.get('date', '')}：{item.get('note', '')}")
    lines += ['', '## 更新方式', '',
        '每天从新归档论文中抽取概念推进，只追加有证据的演化节点；与旧结论冲突时标记冲突或推翻，不删除历史。自动科研提案从这里读取当前缺口。',
        '', END, '', '## 我的补充', '']
    path = state and OUT
    old = OUT.read_text(encoding='utf-8') if OUT.exists() else ''
    user = ''
    if '## 我的补充' in old:
        user = old.split('## 我的补充', 1)[1].strip('\n')
    content = '\n'.join(lines)
    if user:
        content += '\n' + user + '\n'
    research.replace(OUT, content.rstrip('\n') + '\n')
    return OUT


def context(max_chars=10000):
    state = load_state() or seed()
    if not state:
        return ''
    rows = ['当前研究脉络：' + state.get('title', ''), state.get('thesis', '')]
    for lineage in state.get('lineages', []):
        rows.append(f"- {lineage['title']}：旧默认 {lineage.get('baseline', '')}")
        active = [step for step in lineage.get('steps', []) if step.get('status') != 'superseded']
        for step in active[-2:]:
            rows.append(f"  最新推进：{step.get('to', '')}；缺口：{step.get('open_question', '')}")
    text = '\n'.join(rows)
    return text[:max_chars]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['seed', 'update', 'render', 'status'], nargs='?', default='update')
    parser.add_argument('--limit', type=int, default=8)
    parser.add_argument('--date')
    args = parser.parse_args()
    if args.action == 'seed':
        state = seed()
    elif args.action == 'update':
        state = update(limit=args.limit, date=args.date)
    elif args.action == 'render':
        state = render()
    else:
        state = load_state()
        print(json.dumps(lineage_summary(state or seed()), ensure_ascii=False, indent=2))
    print(OUT if state else '')


if __name__ == '__main__':
    main()
