"""verify_bootstrap.py 的快速／完整兩層（2026-12-10 Q79）：只改文件不必重跑完整驗證，程式、未追蹤的新檔或
環境一變就要重跑；分層的名單指得到真的步驟與測試。"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load():
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import run_tests
        import verify_bootstrap
    finally:
        sys.path.remove(str(ROOT / 'tools'))
    return verify_bootstrap, run_tests


class FullInputsTests(unittest.TestCase):
    def setUp(self):
        self.vb, _ = load()
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='verify-modes-'))
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        def git(*args):
            subprocess.run(['git', *args], cwd=self.tmp, env=env, check=True, capture_output=True)
        git('init', '-q')
        for rel, text in {'HANDOFF.md': 'a\n', 'docs/x.md': 'a\n', 'tools/t.py': 'a\n', 'README.md': 'a\n',
                          '.gitignore': 'ignored.txt\n'}.items():
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / rel).write_text(text, encoding='utf-8')
        git('add', '.')
        self.base = self.vb.full_inputs_digest(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def changed(self, rel, text='b\n'):
        (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp / rel).write_text(text, encoding='utf-8')
        return self.vb.full_inputs_digest(self.tmp) != self.base

    def test_documents_do_not_need_full(self):
        self.assertIsNotNone(self.base)
        self.assertFalse(self.changed('HANDOFF.md'))
        self.assertFalse(self.changed('docs/x.md'))
        self.assertFalse(self.changed('docs/new.md'))
        self.assertFalse(self.changed('ignored.txt'))

    def test_program_and_unlisted_files_need_full(self):
        self.assertTrue(self.changed('tools/t.py'))

    def test_readme_and_new_untracked_file_need_full(self):
        self.assertTrue(self.changed('README.md'))
        self.tearDown()
        self.setUp()
        self.assertTrue(self.changed('src/new.py'))


class WhyFullTests(unittest.TestCase):
    def test_reasons(self):
        vb, _ = load()
        env = {'os': 'x', 'python': '3.15', 'git': 'git 2', 'bash': 'bash 5'}
        stamp = {'inputs': 'abc', 'env': env, 'at': 't'}
        self.assertIsNone(vb.why_full(stamp, 'abc', dict(env)))
        self.assertIn('沒有', vb.why_full(None, 'abc', env))
        self.assertIn('程式', vb.why_full(stamp, 'abd', env))
        self.assertIn('git', vb.why_full(stamp, 'abc', dict(env, git='git 3')))
        self.assertIsNotNone(vb.why_full(stamp, None, env))


class TierListTests(unittest.TestCase):
    def test_lists_point_at_real_steps_and_tests(self):
        vb, run_tests = load()
        names = {name for _when, _group, name, _args in vb.PLAN}
        self.assertEqual(sorted(vb.FULL_ONLY - names), [])
        for stem in run_tests.QUICK_TESTS:
            self.assertTrue((ROOT / 'tests' / (stem + '.py')).exists(), stem)
        # 讀 results 的步驟要留在主行程，不能只在完整層。
        self.assertNotIn('step_disable_proofs', vb.FULL_ONLY)


if __name__ == '__main__':
    unittest.main()
