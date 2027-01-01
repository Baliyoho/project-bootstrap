"""verify_bootstrap.py 的快速／完整兩層（2026-12-10 Q79）：只改文件不必重跑完整驗證，程式、未追蹤的新檔或
環境一變就要重跑；分層的名單指得到真的步驟與測試。"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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

    def test_earlier_pass_still_counts_after_switching_back(self):
        """兩條分支輪流驗：切回來時沿用那條分支自己的紀錄；沒驗過的輸入、換過的環境照樣要跑完整。"""
        vb, _ = load()
        env = {'os': 'x'}
        rows = []
        for inputs in ('main', 'branch'):
            rows = vb.add_stamp(rows, {'inputs': inputs, 'env': env, 'at': inputs})
        for inputs in ('main', 'branch'):
            self.assertIsNone(vb.why_full(vb.pick_stamp(rows, inputs, env), inputs, env))
        self.assertIsNotNone(vb.why_full(vb.pick_stamp(rows, 'new', env), 'new', env))
        self.assertIsNotNone(vb.why_full(vb.pick_stamp(rows, 'main', {'os': 'y'}), 'main', {'os': 'y'}))
        self.assertIsNone(vb.pick_stamp([], 'main', env))
        self.assertEqual(len(vb.add_stamp(rows, {'inputs': 'main', 'env': env, 'at': 'again'})), 2)
        for n in range(20):
            rows = vb.add_stamp(rows, {'inputs': str(n), 'env': env, 'at': ''})
        self.assertEqual(len(rows), vb.FULL_STAMPS_KEPT)

    def test_old_single_record_and_broken_file(self):
        vb, _ = load()
        with tempfile.TemporaryDirectory() as raw:
            path = pathlib.Path(raw) / 'stamp.json'
            self.assertEqual(vb.read_stamps(path), [])
            path.write_text('{"inputs": "a"}', encoding='utf-8')
            self.assertEqual(vb.read_stamps(path), [{'inputs': 'a'}])
            path.write_text('壞掉', encoding='utf-8')
            self.assertEqual(vb.read_stamps(path), [])


class PlanTests(unittest.TestCase):
    def test_plan_rows_are_well_formed(self):
        """寫錯字不會報錯的欄位：tier 打錯會讓步驟在快速層消失，名稱打錯要到跑那一步才炸。"""
        vb, run_tests = load()
        names = [step.name for step in vb.PLAN]
        self.assertEqual(len(names), len(set(names)))
        for step in vb.PLAN:
            with self.subTest(step=step.name):
                self.assertTrue(callable(vb.step_function(step.name)))
                self.assertIn(step.tier, ('quick', 'full'))
                self.assertIn(step.when, (None, 'seen', 'gate'))
                self.assertLessEqual(set(step.args), {'dest', 'pre', 'tmp', 'work', 'seen', 'collect', 'misread', 'produced'})
                self.assertIsInstance(step.proves, tuple)
        # 部署驗證（Q94）：只有標 deployed 的步驟；少了這幾步，Windows 的通過就沒驗到 hook、安裝與啟動器。
        deployed = {step.name for step in vb.PLAN if step.deployed}
        self.assertLessEqual({'step_hook', 'step_git_freshness', 'step_wiring_cwd', 'step_codex_windows', 'step_deploy_shape',
                              'step_state_exit', 'step_deployment_lifecycle', 'step_tests'}, deployed)
        self.assertFalse({name for name in deployed if 'repo' in name or 'sync' in name}, '不驗維護本 repo 的項目')
        self.assertEqual([p.stem for p in run_tests.discover('deployed')[0]], list(run_tests.DEPLOYED_TESTS))
        for stem in run_tests.QUICK_TESTS:
            self.assertTrue((ROOT / 'tests' / (stem + '.py')).exists(), stem)
        # 讀 results 的步驟要留在主行程，不能只在完整層。
        self.assertNotIn('step_disable_proofs', vb.FULL_ONLY)


class SingleStepTests(unittest.TestCase):
    """停用證明每一筆只跑一步（2027-01-01）：跑得對，而且單步的結果不能被當成驗證通過。"""

    def test_single_step_is_never_a_pass_and_leaves_no_record(self):
        vb, _ = load()
        path = vb.full_stamp_path()
        before = path.read_bytes() if path and path.exists() else None
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--step', 'step_eol'], cwd=ROOT,
                              env=dict(os.environ, VERIFY_JOBS='1'), capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('判定：未驗證——只跑了 step_eol', done.stdout)
        self.assertNotIn('判定：通過', done.stdout)
        self.assertNotIn('測試套件與需求狀態表', done.stdout)
        self.assertEqual(path.read_bytes() if path and path.exists() else None, before)

    def test_rows_keep_earlier_steps_of_the_same_group_only(self):
        vb, _ = load()
        rows = [(n, step.group, step.name, step.args) for n, step in enumerate(vb.PLAN)]
        def names(step):
            return [row[2] for row in vb.rows_for(rows, step)]
        self.assertEqual(names('step_hook'), ['step_hook'])
        self.assertEqual(names('step_busy'), ['step_hook', 'step_busy'])
        self.assertEqual(names('step_git_freshness'), ['step_hook', 'step_busy', 'step_version_check', 'step_git_freshness'])
        self.assertEqual(names('step_tests'), ['step_tests'])       # main 只表示在主行程跑，不是共用狀態的一組
        self.assertEqual(names('step_fill'), [])                    # 排在 PLAN 之前的三步一定會跑
        self.assertNotIn('step_disable_proofs', vb.single_steps())

    def test_outcomes(self):
        load()
        import verify_mutants as vm
        failed, passed = '[ FAIL ] 甲  — 壞了\n', '[  ok  ] 甲  — 好\n[ FAIL ] 乙  — 壞了\n'
        self.assertEqual(vm.judge('甲', failed), 'killed')
        self.assertEqual(vm.judge('甲', passed), 'survived')        # 別項失敗不算證明
        self.assertEqual(vm.judge('甲', 'Traceback (most recent call last):\n'), 'crashed')
        self.assertTrue(vm.sound('甲', passed))
        for output in (failed, '', '[ skip ] 甲\n', '[  ok  ] 甲的另一項\n'):    # 沒通過、沒跑到、跳過、只是名稱相近
            self.assertFalse(vm.sound('甲', output), output)

    def test_misplaced_step_is_reported(self):
        load()
        import verify_mutants as vm
        spec = {'mutants': [{'check': '甲', 'step': 'step_a'}, {'check': '甲', 'step': 'step_b'}, {'check': '甲'},
                            {'check': '這次沒跑到', 'step': 'step_x'}]}
        self.assertEqual(vm.misplaced(spec, {'甲': {'step_a'}}), [('甲', 'step_a', 'step_b'), ('甲', 'step_a', '（沒寫）')])


class ExemptReadTests(unittest.TestCase):
    def test_unlisted_test_reading_a_document_is_an_error(self):
        """沒列進 QUICK_TESTS 的測試讀了範圍外的文件 → 錯誤；列了、或讀的是範圍內的檔 → 照常。"""
        _, run_tests = load()

        def unit(stem, rel):
            class Reads(unittest.TestCase):
                def runTest(self):
                    (root / rel).read_text(encoding='utf-8')
            with patch.object(run_tests.unittest.defaultTestLoader, 'loadTestsFromName', lambda name: Reads()), \
                    patch.object(run_tests, 'ROOT', root):
                return run_tests.run_unit('tests.%s.Reads' % stem)
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for rel in ('HANDOFF.md', 'README.md'):
                (root / rel).write_text('x', encoding='utf-8')
            result = unit('test_other', 'HANDOFF.md')
            self.assertEqual((result[2], result[4]), (1, False))
            self.assertIn('HANDOFF.md', result[5])
            self.assertTrue(unit('test_other', 'README.md')[4])
            self.assertTrue(unit(run_tests.QUICK_TESTS[0], 'HANDOFF.md')[4])


if __name__ == '__main__':
    unittest.main()
