"""Verifier execution changes must preserve failures, skips and child cleanup."""
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from contextlib import contextmanager, redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import verify_bootstrap as verifier


@contextmanager
def empty_results():
    """各檢查模組共用同一個 results 清單：就地清空再還原，不能換成另一個清單。"""
    kept = list(verifier.results)
    verifier.results.clear()
    try:
        yield
    finally:
        verifier.results[:] = kept


class VerifierExecutionTests(unittest.TestCase):
    def test_hook_switches_are_not_inherited(self):
        # 外面設了 BOOTSTRAP_VERSION_CHECK=off，驗證器的子程序環境也不能帶著它，否則落後偵測會跟著閉嘴。
        code = ('import sys; sys.path.insert(0, %r); import verify_bootstrap as v; '
                'print(sorted(k for k in v.GIT_ENV if k.startswith("BOOTSTRAP_")))'
                % str(Path(verifier.__file__).parent))
        env = dict(verifier.os.environ, BOOTSTRAP_VERSION_CHECK='off', BOOTSTRAP_FRESHNESS='x')
        got = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True,
                             encoding='utf-8')
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout.strip(), '[]')

    def test_product_checker_leaves_no_bytecode_next_to_the_template(self):
        # 範本目錄多出 __pycache__，重生部署包就會中斷；載入時不能寫 bytecode，不管環境有沒有 PYTHONDONTWRITEBYTECODE。
        import shutil, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / 'check_system.py.tmpl'
            shutil.copy(verifier.PRODUCT_CHECKER, copy)
            with patch.object(sys, 'dont_write_bytecode', False):
                verifier.product_checker(copy)
                self.assertFalse(sys.dont_write_bytecode)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ['check_system.py.tmpl'])

    def test_background_keeps_large_output_and_failure(self):
        command = [sys.executable, '-c',
                   'import sys; print("x"*200000); print("bad",file=sys.stderr); sys.exit(7)']
        with verifier.background_command(command, verifier.ROOT) as collect:
            result = collect()
        self.assertEqual(result.returncode, 7)
        self.assertEqual(len(result.stdout.strip()), 200000)
        self.assertEqual(result.stderr.strip(), 'bad')

    def test_exception_reaps_child(self):
        real_popen = subprocess.Popen
        children = []
        def capture(*args, **kwargs):
            child = real_popen(*args, **kwargs)
            children.append(child)
            return child
        with patch.object(verifier.subprocess, 'Popen', capture):
            with self.assertRaisesRegex(RuntimeError, 'fixture'):
                with verifier.background_command(
                        [sys.executable, '-c', 'import time; time.sleep(30)'], verifier.ROOT):
                    raise RuntimeError('fixture')
        self.assertIsNotNone(children[0].poll())

    def test_invalid_or_failed_regression_is_not_success(self):
        valid = json.dumps({'passed': True, 'registry_errors': [],
                            'tests': {'run': 1, 'failed': 0, 'errors': 0,
                                      'skipped': 0, 'needs_uv': []}})
        for code, output, expected in [(0, valid, 'OK'), (7, valid, 'FAIL'),
                                        (0, '{}', 'FAIL'), (0, 'not json', 'FAIL')]:
            with self.subTest(code=code, output=output):
                with empty_results(), redirect_stdout(io.StringIO()):
                    verifier.step_tests(subprocess.CompletedProcess([], code, output, ''))
                    self.assertEqual(verifier.results[-1][0], expected)

    def test_deployed_diagnostics_keep_first_failure_and_skip(self):
        import run_tests
        parts = [(1, 1, 0, 0, False, 'FAIL: first\n'),
                 (1, 0, 0, 0, True, 'ok\n' * 5000),
                 (1, 0, 1, 0, False, 'ERROR: second\n' + 'x' * 13000),
                 (1, 0, 0, 1, True, 'skipped: third\n')]
        report = run_tests.build_report(parts, [], [], 'deployed')
        with empty_results(), redirect_stdout(io.StringIO()):
            verifier.step_tests(subprocess.CompletedProcess([], 1, json.dumps(report),
                                                            run_tests.problem_output(parts)))
            status, title, detail = verifier.results[-1]
            self.assertEqual((status, title), ('FAIL', '部署後實跑'))
            for token in ('FAIL: first', 'ERROR: second', 'skipped: third', '執行 4'):
                self.assertIn(token, detail)
            self.assertNotIn('ok\n', detail)
            self.assertNotIn('需求狀態表', detail)

    def test_quiet_keeps_failures_skips_and_exit_codes(self):
        for status, expected in [('OK', 0), ('FAIL', 2), ('SKIP', 1)]:
            with self.subTest(status=status):
                output = io.StringIO()
                with patch.object(sys, 'argv', ['verify_bootstrap.py', '--quiet']), \
                        empty_results(), \
                        patch.object(verifier.RUN, 'quiet', False), \
                        patch.object(verifier, 'run_checks',
                                     lambda d, t: verifier.record(status, 'fixture', 'detail')), \
                        redirect_stdout(output):
                    self.assertEqual(verifier.main(), expected)
                self.assertEqual('fixture' in output.getvalue(), status != 'OK')
                if status != 'OK':
                    self.assertIn('detail', output.getvalue())


if __name__ == '__main__':
    unittest.main()
