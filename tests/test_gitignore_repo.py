"""F43a: a secret file listed in the deployed .gitignore is refused by git add.

Uses the real template in a temporary repository, so mutation runs leave it out.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'src/kit/files/.gitignore.tmpl'
SECRETS = ('.env', '.env.local', '.claude/settings.local.json', 'keys/service.json')


class GitignoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git('init', '-q')
        for name in (*SECRETS, 'plain.txt'):
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('not-a-real-secret', encoding='utf-8')

    def git(self, *args):
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        return subprocess.run(['git', *args], cwd=self.repo, env=env, capture_output=True, text=True,
                              encoding='utf-8')

    def staged(self):
        return self.git('diff', '--cached', '--name-only').stdout.split()

    def test_git_refuses_each_excluded_secret(self):
        text = TEMPLATE.read_text(encoding='utf-8')
        # 訪談填的兩個空位：都換成一條專案自己的祕密檔。
        text, filled = re.subn(r'\{\{[A-Z_]+\}\}', 'keys/service.json', text)
        self.assertEqual(filled, 2)
        (self.repo / '.gitignore').write_text(text, encoding='utf-8')
        for name in SECRETS:
            with self.subTest(name=name):
                self.assertNotEqual(self.git('add', name).returncode, 0)
        self.assertEqual(self.staged(), [])
        self.assertEqual(self.git('add', 'plain.txt').returncode, 0)
        self.assertEqual(self.staged(), ['plain.txt'])

    def test_without_the_rules_git_would_take_them(self):
        self.assertEqual(self.git('add', *SECRETS).returncode, 0)
        self.assertEqual(len(self.staged()), len(SECRETS))


if __name__ == '__main__':
    unittest.main()
