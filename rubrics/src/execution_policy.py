"""Load complex-task execution cards only for a matching, confirmed rubric."""
import json
from pathlib import Path

import core

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / '配置/复杂任务执行/阶段卡.json'
STAGES = ('assess', 'propose', 'evaluate', 'dispatch')


def render(snapshot, path=None):
    # Complexity is supplied from actual task assessment, never guessed from keywords.
    if snapshot.get('channel') != 'cli' or snapshot.get('complexity') != 'complex':
        return ''
    policy = json.loads((path or PATH).read_text(encoding='utf-8'))
    matched = {item['id'] for item in core.match(snapshot)}
    if not set(policy['source_rule_ids']).issubset(matched):
        return ''
    lines = ['【复杂任务执行 · 元推理】',
             '依据：' + '、'.join(policy['source_rule_ids']) + '；以下为执行细则。']
    lines += ['- ' + rule for rule in policy['common']]
    stage = snapshot.get('execution_stage')
    if stage is not None:
        if stage not in STAGES:
            raise ValueError('Unknown execution stage: ' + str(stage))
        card = policy['stages'][stage]
        lines += [f'【执行环节：{card["title"]} / {stage}】',
                  '目标：' + card['goal']]
        lines += ['- ' + rule for rule in card['rules']]
        lines += ['产出：' + card['output']]
    else:
        lines += ['每个关键工作批次循环：更新现状 → 列出选择 → 权衡成本 → 执行验证。',
                  '按需用 execution_stage 加载当前环节；不要求每一步独立模型调用。']
    lines += ['细则：' + str(ROOT / policy['details'])]
    return '\n'.join(lines)
