"""Complex-task routing, evidence/lifecycle gates and independent stage cards."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import bridge
import config
import core
import episodes
import execution_policy
import genome

EP = {'id': 'ep-complex-test', 'ts': '2026-01-01T00:00:00Z',
      'role': 'user', 'text': '复杂任务调用前述元推理机制。'}
SNAP = {'channel': 'cli', 'complexity': 'complex'}


def rule():
    ident = json.loads(execution_policy.PATH.read_text(encoding='utf-8'))['source_rule_ids'][0]
    item = genome.draft(ident)
    item['kind'] = 'evaluation_principle'
    item['genome']['judgment']['statement'] = {
        'value': EP['text'], 'basis': 'explicit', 'evidence_ids': ['e1']}
    item['evidence'] = [{'id': 'e1', 'episode_id': EP['id'], 'quote': EP['text']}]
    item['lifecycle'].update(status='confirmed', created_at='2026-01-02T00:00:00Z',
                             confirmed_at='2026-01-03T00:00:00Z', review_note='test review')
    item['applicability'].update(reviewed=True, review_note='test scope', required=[
        {'field': 'channel', 'op': 'eq', 'value': 'cli'},
        {'field': 'complexity', 'op': 'eq', 'value': 'complex'}])
    return item


class ExecutionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.items = [rule()]
        self.patches = [patch.object(core, 'load', side_effect=lambda: self.items),
                        patch.object(episodes, 'load', return_value=[EP]),
                        patch.object(config, 'is_mounted', return_value=True)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def test_complex_cli_receives_rule_and_execution_card(self):
        value = bridge.context(SNAP)
        self.assertIn(EP['text'], value)
        self.assertEqual(value.count('【复杂任务执行 · 元推理】'), 1)

    def test_absent_simple_unknown_and_other_channel_do_not_load(self):
        for snap in ({}, {'channel': 'cli'}, dict(SNAP, complexity='simple'),
                     dict(SNAP, complexity='unknown'), dict(SNAP, channel='batch')):
            self.assertEqual(execution_policy.render(snap), '')
            self.assertNotIn('【复杂任务执行 · 元推理】', bridge.context(snap))

    def test_draft_retired_and_unreviewed_do_not_activate(self):
        for status in ('draft', 'retired'):
            self.items = [rule()]
            self.items[0]['lifecycle']['status'] = status
            self.assertEqual(execution_policy.render(SNAP), '')
        self.items = [rule()]
        self.items[0]['applicability']['reviewed'] = False
        self.assertEqual(execution_policy.render(SNAP), '')

    def test_unverified_source_does_not_activate(self):
        self.items[0]['evidence'][0]['quote'] = '并不存在的用户原话'
        self.assertEqual(execution_policy.render(SNAP), '')

    def test_stage_cards_do_not_load_other_stages(self):
        for stage in execution_policy.STAGES:
            value = execution_policy.render(dict(SNAP, execution_stage=stage))
            self.assertIn(' / ' + stage + '】', value)
            self.assertEqual(value.count('【执行环节：'), 1)
            self.assertLess(len(value), 1300)
        self.assertNotIn('【执行环节：', execution_policy.render(SNAP))
        with self.assertRaises(ValueError):
            execution_policy.render(dict(SNAP, execution_stage='invented'))

    def test_industry_path_keeps_both_independent_stage_cards(self):
        value = bridge.context(dict(SNAP, task='industry_insight', stage='verify',
                                    execution_stage='evaluate', project='research'))
        self.assertIn('深核', value)
        self.assertIn(' / evaluate】', value)
        self.assertIn('【复杂任务执行 · 元推理】', value)
        self.assertNotIn('episode_id', value)
        # Existing batch snapshots without complexity retain their compact path.
        simple = bridge.context({'task': 'industry_insight', 'stage': 'verify'})
        self.assertNotIn('【复杂任务执行 · 元推理】', simple)
        self.assertLess(len(simple), 650)

    def test_mount_off_disables_both_routes(self):
        with patch.object(config, 'is_mounted', return_value=False):
            for snap in (SNAP, dict(SNAP, task='industry_insight', stage='verify')):
                self.assertEqual(bridge.context(snap), '')

    def test_project_is_not_required_or_inferred(self):
        self.assertIn('【复杂任务执行 · 元推理】', bridge.context(SNAP))
        self.assertIn('【复杂任务执行 · 元推理】',
                      bridge.context(dict(SNAP, project='another-project')))


if __name__ == '__main__':
    unittest.main()
