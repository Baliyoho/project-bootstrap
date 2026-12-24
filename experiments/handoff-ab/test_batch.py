"""批次守門（D15）：沒標用途、沒登記、超過 24 次、Codex 用量到 85% 都不呼叫模型。全部離線。"""
import ast
import contextlib
import io
import json
import os
import pathlib
import re
import tempfile
import unittest
from unittest import mock

import batch
import codex_run
import run
from common import ARMS, SCENARIOS

HERE = pathlib.Path(__file__).resolve().parent


class BatchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        for patch in (mock.patch.object(batch, 'LEDGER', self.root / 'ledger.jsonl'),
                      mock.patch.object(batch, 'HERE', 'macos'),
                      mock.patch.dict(os.environ)):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop('HANDOFF_AB_PURPOSE', None)
        os.environ.pop('HANDOFF_AB_DROP_RULE', None)
        os.environ.pop('HANDOFF_AB_NO_FACTS', None)
        os.environ.pop('HANDOFF_AB_LIMIT', None)

    def register(self, planned, decision='Q90', approved=True):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            code = batch.register(decision, 'claude', 'macos', planned, ['v4-drift'], approved)
        return code, shown.getvalue()

    def charge(self, times, area='a', tool='claude', scenario='v4-drift'):
        folder = self.root / area
        folder.mkdir(exist_ok=True)
        for _ in range(times):
            batch.charge(folder, 'cell', tool, scenario)
        return folder

    def test_purpose_is_required(self):
        for value in ('', 'compare:', 'compare:看看', 'compare:看看/1', 'compare:Q90', 'compare:Q90/0', 'other'):
            os.environ['HANDOFF_AB_PURPOSE'] = value
            with self.assertRaises(SystemExit):
                self.charge(1)
        self.assertFalse((self.root / 'a' / 'calls.log').exists())

    def test_acceptance_is_logged_but_not_counted(self):
        os.environ['HANDOFF_AB_PURPOSE'] = 'acceptance'
        folder = self.charge(30)
        self.assertEqual(len((folder / 'calls.log').read_text(encoding='utf-8').splitlines()), 30)
        self.assertEqual(batch.rows(), [])

    def test_dropping_a_rule_is_never_acceptance(self):
        for name, value in (('HANDOFF_AB_DROP_RULE', '4'), ('HANDOFF_AB_NO_FACTS', '1')):
            with mock.patch.dict(os.environ, {'HANDOFF_AB_PURPOSE': 'acceptance', name: value}), \
                    self.assertRaisesRegex(SystemExit, '對照實測'):
                self.charge(1)

    def test_fixture_variant_must_match_the_approved_batch(self):
        os.environ['HANDOFF_AB_DROP_RULE'] = '4'
        self.assertIn('起點：拿掉共用規則 4', self.register(2)[1])
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        self.charge(1)
        os.environ['HANDOFF_AB_NO_FACTS'] = '1'
        with self.assertRaisesRegex(SystemExit, '起點是 拿掉共用規則 4、沒有開場'):
            self.charge(1)
        del os.environ['HANDOFF_AB_NO_FACTS'], os.environ['HANDOFF_AB_DROP_RULE']
        with self.assertRaisesRegex(SystemExit, '起點是 現行範本'):
            self.charge(1)

    def test_comparison_needs_registration(self):
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        with self.assertRaisesRegex(SystemExit, '0 筆登記'):
            self.charge(1)

    def test_calls_stop_at_registered_number_across_areas_and_spelling(self):
        self.register(3)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        self.charge(2, 'a')
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:q90/1'
        self.charge(1, 'b')
        with self.assertRaisesRegex(SystemExit, '已用 3 次'):
            self.charge(1, 'c')
        self.assertFalse((self.root / 'c' / 'calls.log').exists())
        self.assertEqual(batch.totals('Q90'), (3, 3))

    def test_call_must_match_the_approved_batch(self):
        self.register(3)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        with self.assertRaisesRegex(SystemExit, '工具是 codex'):
            self.charge(1, tool='codex')
        with self.assertRaisesRegex(SystemExit, '情境是 v4-cost'):
            self.charge(1, scenario='v4-cost')
        with mock.patch.object(batch, 'HERE', 'windows'), self.assertRaisesRegex(SystemExit, '平台是 windows'):
            self.charge(1)
        self.assertEqual(batch.totals('Q90'), (3, 0))
        self.charge(1)
        self.assertEqual(batch.totals('Q90'), (3, 1))

    def test_antigravity_cli_can_be_registered_but_not_the_app(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(batch.register('Q90', 'antigravity-cli', 'macos', 1, ['v4-drift'], True), 0)
            with self.assertRaisesRegex(SystemExit, '工具只能是'):
                batch.register('Q90', 'antigravity-app', 'macos', 1, ['v4-drift'], True)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        with self.assertRaisesRegex(SystemExit, '工具是 claude'):
            self.charge(1)
        self.charge(1, tool='antigravity-cli')
        self.assertEqual(batch.totals('Q90'), (1, 1))

    def test_a_batch_cannot_use_another_batchs_calls(self):
        self.register(1)
        self.register(2)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        self.charge(1)
        with self.assertRaises(SystemExit):      # 決策還剩 2 次，但那是第 2 批的
            self.charge(1)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/2'
        self.charge(2)

    def test_decision_limit_holds_even_if_the_batch_has_calls_left(self):
        # 兩台機器各自登記、合併後的帳本可能超過 24 次。
        self.register(24)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        self.charge(24)
        batch.write({'kind': 'batch', 'batch': 'Q90/2', 'decision': 'Q90', 'tool': 'claude',
                     'platform': 'macos', 'planned': 5, 'scenarios': ['v4-drift']})
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/2'
        with self.assertRaisesRegex(SystemExit, '累計已用 24 次'):
            self.charge(1)

    def test_duplicate_batch_number_is_an_error(self):
        self.register(1)
        batch.write(batch.rows()[0])
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        with self.assertRaisesRegex(SystemExit, '2 筆登記'):
            self.charge(1)

    def test_status_lists_each_batch(self):
        self.register(3)
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        self.charge(2)
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(batch.main(['status']), 0)
        self.assertIn('Q90/1：claude、macos、v4-drift；登記 3、已用 2', shown.getvalue())

    def test_split_batches_do_not_reset_the_limit(self):
        self.register(12)
        self.register(12)
        with self.assertRaises(SystemExit):
            self.register(1)
        self.assertEqual(batch.totals('Q90')[0], 24)
        self.assertEqual(self.register(24, 'Q91')[0], 0)      # 別的決策另外算

    def test_registration_without_approval_only_prints(self):
        code, shown = self.register(5, approved=False)
        self.assertEqual(code, 3)
        for word in ('Q90', 'claude', 'macos', 'v4-drift', '預計呼叫數：5', '85%'):
            self.assertIn(word, shown)
        self.assertEqual(batch.rows(), [])

    def test_broken_ledger_is_an_error(self):
        batch.LEDGER.write_text('{broken\n', encoding='utf-8')
        os.environ['HANDOFF_AB_PURPOSE'] = 'compare:Q90/1'
        with self.assertRaises(ValueError):
            batch.gate('claude', 'v4-drift')

    def test_runners_stop_before_building_anything(self):
        touched = mock.Mock(side_effect=AssertionError('守門沒擋住'))
        with mock.patch.object(run, 'preflight', touched), mock.patch.object(run.build, 'build', touched), \
                mock.patch.object(codex_run, 'preflight', touched), mock.patch('subprocess.run', touched):
            with self.assertRaisesRegex(SystemExit, '用途'):
                run.one(self.root, SCENARIOS[0], ARMS[0], 1)
            with self.assertRaisesRegex(SystemExit, '用途'):
                codex_run.run_one(self.root, SCENARIOS[0], 1)

    def test_only_batch_writes_the_call_log(self):
        # 新執行器自己寫 calls.log 就繞過了守門。
        writes = re.compile(r"""calls\.log'\)?(\.open\(|, )'a'""")
        self.assertEqual([p.name for p in sorted(HERE.glob('*.py')) if writes.search(p.read_text(encoding='utf-8'))],
                         ['batch.py'])

    def test_every_runner_checks_usage_and_names_tool_and_scenario(self):
        callers = []
        for path in sorted(HERE.glob('*.py')):
            if path.name in ('batch.py', 'test_batch.py'):
                continue
            calls = [node for node in ast.walk(ast.parse(path.read_text(encoding='utf-8')))
                     if isinstance(node, ast.Call)]
            charges = [node for node in calls if ast.unparse(node.func) == 'batch.charge']
            if charges:
                callers.append(path.name)
                self.assertTrue(all(len(node.args) >= 4 for node in charges), path.name)
                self.assertTrue(any(ast.unparse(node.func).split('.')[-1] == 'usage_gate' for node in calls), path.name)
        self.assertEqual(len(callers), 10, callers)      # 新執行器也要列進來


class CodexUsageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop('HANDOFF_AB_LIMIT', None)

    def record(self, primary, secondary, name='a', mtime=1, reached=None, resets=2000):
        path = self.root / 'codex-home' / 'sessions' / (name + '.jsonl')
        path.parent.mkdir(parents=True, exist_ok=True)
        limits = {'primary': {'used_percent': primary, 'resets_at': resets},
                  'secondary': {'used_percent': secondary, 'resets_at': 9000},
                  'rate_limit_reached_type': reached}
        path.write_text(json.dumps({'type': 'event_msg', 'payload': {'type': 'token_count', 'rate_limits': limits}})
                        + '\n', encoding='utf-8')
        os.utime(path, (mtime, mtime))

    def problem(self):
        return codex_run.limit_problem(self.root, now=1000)

    def test_no_record_passes(self):
        self.assertIsNone(self.problem())

    def test_either_window_at_the_limit_blocks(self):
        self.record(84, 84)
        self.assertIsNone(self.problem())
        self.record(85, 1)
        self.assertIn('85%', self.problem())
        self.record(1, 86)
        self.assertIn('86%', self.problem())

    def test_reset_window_is_ignored(self):
        self.record(99, 10, resets=999)
        self.assertIsNone(self.problem())

    def test_reached_limit_blocks(self):
        self.record(10, 10, reached='rate_limit_reached')
        self.assertIn('限流', self.problem())

    def test_latest_record_wins(self):
        self.record(99, 1, 'old', 1)
        self.record(10, 1, 'new', 2)
        self.assertIsNone(self.problem())

    def test_gate_raises_before_the_call(self):
        self.record(90, 1, resets=None)
        with self.assertRaisesRegex(SystemExit, '用量守門'):
            codex_run.usage_gate(self.root)


if __name__ == '__main__':
    unittest.main()
