"""D10 改過的起點：拿掉一條共用規則、沒有開場 [facts]。只差那一處，制度檢查仍通過。全部離線。"""
import difflib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import build
import codex_run
import score
from common import read


class DropRuleTest(unittest.TestCase):
    def seed(self, rule, silent=''):
        tmp = tempfile.TemporaryDirectory(prefix='pb-drop-')
        self.addCleanup(tmp.cleanup)
        seed = pathlib.Path(tmp.name) / 'seed'
        with mock.patch.dict(os.environ, {'HANDOFF_AB_DROP_RULE': rule, 'HANDOFF_AB_NO_FACTS': silent}):
            build.assemble(seed, 'full')
        return seed

    def removed(self, before, after, rel):
        diff = [line for line in difflib.ndiff(read(before / rel).splitlines(), read(after / rel).splitlines())
                if line[:2] in ('- ', '+ ')]
        self.assertFalse([line for line in diff if line.startswith('+ ')], rel)
        return [line[2:] for line in diff]

    def test_only_that_rule_and_its_rationale_disappear(self):
        full = self.seed('')
        for rule in ('4', '15'):          # 一行的、有續行的
            cut = self.seed(rule)
            names = lambda root: {p.relative_to(root).as_posix() for p in root.rglob('*')
                                  if p.is_file() and '__pycache__' not in p.parts}
            self.assertEqual(names(full), names(cut))
            changed = {n for n in names(full) if (full / n).read_bytes() != (cut / n).read_bytes()} - {'HANDOFF.md'}
            self.assertEqual(changed, {'AGENTS.md', 'docs/rationale.md', 'tools/check_system.py'})
            digests = [line for line in difflib.ndiff(read(full / 'tools/check_system.py').splitlines(),
                                                      read(cut / 'tools/check_system.py').splitlines()) if line[:2] == '+ ']
            self.assertEqual(len(digests), 2, digests)          # 只換那兩個區段的摘要
            lines = self.removed(full, cut, 'AGENTS.md')
            self.assertTrue(lines[0].startswith(rule + '. '))
            self.assertTrue(all(line.startswith(' ') for line in lines[1:]), lines)
            heads = [line for line in self.removed(full, cut, 'docs/rationale.md') if line.startswith('#')]
            self.assertEqual(len(heads), 1)
            self.assertTrue(heads[0].startswith('### 共用規則 %s：' % rule))

    def test_system_check_still_passes(self):
        cut = self.seed('4', '1')
        for args in (['init', '-q'], ['add', '.']):
            subprocess.run(['git', *args], cwd=cut, check=True)
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=cut,
                              capture_output=True, text=True, encoding='utf-8')
        # 2026-12-27 起起點的受管檔摘要跟著改：不改的話交接程式會擋下提交，Q153 有四格因此停在提交前。
        self.assertEqual(done.returncode, 0, done.stdout[-600:])
        self.assertNotIn('與部署範本不同', done.stdout)

    def test_no_facts_only_removes_the_session_start_hook(self):
        full, cut = self.seed(''), self.seed('', '1')
        names = [p.relative_to(full).as_posix() for p in full.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        changed = {n for n in names if (full / n).read_bytes() != (cut / n).read_bytes()} - {'HANDOFF.md'}
        self.assertEqual(changed, {'.claude/settings.json', '.codex/hooks.json', '.agents/hooks.json',
                                   'tools/check_system.py'})
        for rel in ('.claude/settings.json', '.codex/hooks.json'):
            before, after = (json.loads(read(root / rel)) for root in (full, cut))
            self.assertIn('git-freshness', json.dumps(before['hooks'].pop('SessionStart')))
            self.assertEqual(before, after)
        before, after = (json.loads(read(root / '.agents/hooks.json')) for root in (full, cut))
        self.assertIn('git-freshness', json.dumps(before['project-handoff'].pop('SessionStart')))
        self.assertEqual(before, after)
        with self.assertRaises(SystemExit):
            self.seed('', 'yes')

    def claude_problems(self, silent, facts):
        with tempfile.TemporaryDirectory() as tmp:
            run = pathlib.Path(tmp)
            (run / 'meta.json').write_text(json.dumps({'no_facts': silent}), encoding='utf-8')
            events = [{'type': 'system', 'subtype': 'init', 'model': 'claude-opus-5-6', 'skills': ['handoff']},
                      {'type': 'system', 'subtype': 'hook_response', 'output': '[facts] 時間' if facts else ''},
                      {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': '開場沒有 [facts]'}]}},
                      {'type': 'result', 'subtype': 'success', 'is_error': False, 'result': 'x'}]
            (run / 'stream.jsonl').write_text('\n'.join(map(json.dumps, events)) + '\n', encoding='utf-8')
            return score.validity(run, 'full')

    def codex_problems(self, silent, facts):
        with tempfile.TemporaryDirectory() as tmp:
            run = pathlib.Path(tmp) / 'runs' / 'cell'
            run.mkdir(parents=True)
            sessions = pathlib.Path(tmp) / 'codex-home' / 'sessions'
            sessions.mkdir(parents=True)
            (run / 'meta.json').write_text(json.dumps({'no_facts': silent}), encoding='utf-8')
            (run / 'codex-events.jsonl').write_text(json.dumps({'type': 'thread.started', 'thread_id': 't1'}) + '\n',
                                                    encoding='utf-8')
            text = '[facts] 時間 x\n[facts] 已 fetch' if facts else 'hello'
            (sessions / 'rollout-t1.jsonl').write_text(json.dumps({'type': 'response_item', 'payload': {
                'role': 'developer', 'content': [{'type': 'input_text', 'text': text}]}}) + '\n', encoding='utf-8')
            return codex_run.codex_validity(run)

    def test_validity_follows_the_fixture(self):
        for problems in (self.claude_problems, self.codex_problems):
            for silent in (False, True):
                for facts in (False, True):
                    hits = [p for p in problems(silent, facts) if '[facts]' in p]
                    self.assertEqual(bool(hits), silent == facts, (problems.__name__, silent, facts, hits))

    def test_unknown_rule_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, '命中數是 0'):
            self.seed('99')
        with self.assertRaises(SystemExit):
            self.seed('四')


if __name__ == '__main__':
    unittest.main()
