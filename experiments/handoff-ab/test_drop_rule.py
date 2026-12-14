"""拿掉一條共用規則的起點（D10）：只少那一條與它的理由，制度檢查仍通過。全部離線。"""
import difflib
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import build
from common import read


class DropRuleTest(unittest.TestCase):
    def seed(self, rule):
        tmp = tempfile.TemporaryDirectory(prefix='pb-drop-')
        self.addCleanup(tmp.cleanup)
        seed = pathlib.Path(tmp.name) / 'seed'
        with mock.patch.dict(os.environ, {'HANDOFF_AB_DROP_RULE': rule}):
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
            self.assertEqual(changed, {'AGENTS.md', 'docs/rationale.md'})
            lines = self.removed(full, cut, 'AGENTS.md')
            self.assertTrue(lines[0].startswith(rule + '. '))
            self.assertTrue(all(line.startswith(' ') for line in lines[1:]), lines)
            heads = [line for line in self.removed(full, cut, 'docs/rationale.md') if line.startswith('#')]
            self.assertEqual(len(heads), 1)
            self.assertTrue(heads[0].startswith('### 共用規則 %s：' % rule))

    def test_system_check_still_passes(self):
        cut = self.seed('4')
        for args in (['init', '-q'], ['add', '.']):
            subprocess.run(['git', *args], cwd=cut, check=True)
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=cut,
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stdout[-600:])

    def test_unknown_rule_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, '命中數是 0'):
            self.seed('99')
        with self.assertRaises(SystemExit):
            self.seed('四')


if __name__ == '__main__':
    unittest.main()
