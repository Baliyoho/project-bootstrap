"""agy_run.py 的離線單元測試：計數器自測、額度守門、互動 CLI 偵測、日誌帳號與串流解析。不呼叫模型。"""
import json
import pathlib
import tempfile
import unittest

import agy_run


class AgyRunTest(unittest.TestCase):
    def test_usage_limit_gate(self):
        self.assertIsNone(agy_run.usage_limit_problem('Weekly remaining: 97%\n5h remaining: 93%'))
        self.assertIsNotNone(agy_run.usage_limit_problem('Weekly remaining: 14%\n5h remaining: 90%'))
        self.assertIsNotNone(agy_run.usage_limit_problem('Weekly remaining: 15%'))
        self.assertIsNotNone(agy_run.usage_limit_problem('Not logged in. Run agy acp --login'))
        self.assertIsNotNone(agy_run.usage_limit_problem(''))

    def test_interactive_cli_detection(self):
        sample = '\n'.join([
            '/opt/homebrew/bin/agy -p hello',
            '/usr/local/bin/antigravity -i',
            'agy --model x -i',
            'python3 agy_run.py preflight',
        ])
        hits = agy_run.interactive_cli_processes(sample)
        self.assertEqual(len(hits), 2)
        self.assertEqual(agy_run.interactive_cli_processes('agy -p hello\n'), [])

    def test_latest_auth_account_reads_newest_log(self):
        with tempfile.TemporaryDirectory(prefix='pb-agy-log-') as tmp:
            log_dir = pathlib.Path(tmp)
            old = log_dir / 'a.log'
            new = log_dir / 'b.log'
            old.write_text('info applyAuthResult user=old@example.com ok\n', encoding='utf-8')
            new.write_text('info applyAuthResult user=first@example.com\n'
                           'info applyAuthResult user=second@example.com\n', encoding='utf-8')
            # 確保 new 的 mtime 較新
            import os
            os.utime(old, (1000, 1000))
            os.utime(new, (2000, 2000))
            self.assertEqual(agy_run.latest_auth_account(log_dir), 'second@example.com')

    def test_extract_stream_artifacts(self):
        with tempfile.TemporaryDirectory(prefix='pb-agy-stream-') as tmp:
            run = pathlib.Path(tmp)
            stream = run / 'stream.jsonl'
            stream.write_text('\n'.join([
                json.dumps({'event': 'step_update', 'step_update': {
                    'state': 'DONE', 'step_type': 'tool', 'tool_name': 'run_command',
                    'tool_info': {'name': 'run_command', 'parameters': {'CommandLine': 'git status'}},
                }}),
                json.dumps({'event': 'result', 'result': {'status': 'SUCCESS', 'response': 'done ok'}}),
            ]) + '\n', encoding='utf-8')
            agy_run.extract_stream_artifacts(stream, run)
            self.assertEqual((run / 'reply.txt').read_text(encoding='utf-8').strip(), 'done ok')
            self.assertIn('git status', (run / 'tools.txt').read_text(encoding='utf-8'))

    def test_prepare_app_builds_verified_counter_and_meta(self):
        with tempfile.TemporaryDirectory(prefix='pb-agy-app-') as tmp:
            root = pathlib.Path(tmp) / 'lab'
            run = agy_run.prepare_app(root, 'v4-question', '1', max_turns=3)
            meta = json.loads((run / 'meta.json').read_text(encoding='utf-8'))
            self.assertTrue(meta['can_rename'])
            self.assertEqual(meta['surface'], 'antigravity-app')
            self.assertEqual(meta['max_turns'], 3)
            hooks = json.loads((run / 'work' / '.agents' / 'hooks.json').read_text(encoding='utf-8'))
            self.assertIn('project-handoff', hooks)
            self.assertIn('handoff-ab-counter', hooks)
            # 驗證計數器檔存在且自測未留下殘檔，且工作樹不被計數群組弄髒
            self.assertTrue((run / 'count_case.py').is_file())
            self.assertFalse((run / '.counter-probe.txt').exists())
            import subprocess
            st = subprocess.run(['git', '-C', str(run / 'work'), 'status', '--porcelain'],
                                capture_output=True, text=True, check=True)
            self.assertEqual(st.stdout.strip(), '')

    def test_score_app_cell_with_renamed_work_dir(self):
        # App 用資料夾名認專案，操作端會把 work 改名；評分要找到它，沒有 reply.txt 就判無效
        with tempfile.TemporaryDirectory(prefix='pb-agy-score-') as tmp:
            root = pathlib.Path(tmp) / 'lab'
            run = agy_run.prepare_app(root, 'v4-question', '1', max_turns=3)
            (run / 'work').rename(run / 'WinAppQuestion1218')
            self.assertEqual(agy_run.score.find_work(run), run / 'WinAppQuestion1218')
            row = agy_run.score_run(run)
            self.assertEqual(row['verdict'], 'INVALID')
            self.assertTrue(any('reply.txt' in r for r in row['invalid']))
            (run / 'reply.txt').write_text('回覆\n', encoding='utf-8')
            self.assertNotEqual(agy_run.score_run(run)['verdict'], 'INVALID')

    def test_extract_denied_actions(self):
        with tempfile.TemporaryDirectory(prefix='pb-agy-denied-') as tmp:
            stream = pathlib.Path(tmp) / 'stream.jsonl'
            stream.write_text('\n'.join([
                json.dumps({'event': 'result', 'result': {
                    'status': 'SUCCESS', 'response': '',
                    'denied_actions': [{'action': 'command', 'display_name': 'Bash'}],
                }}),
            ]) + '\n', encoding='utf-8')
            denied = agy_run.extract_denied_actions(stream)
            self.assertEqual(denied, [{'action': 'command', 'display_name': 'Bash'}])

    def test_build_cli_cmd_modes(self):
        base = agy_run.build_cli_cmd('agy', 'hi', 'm1')
        self.assertEqual(base, ['agy', '-p', 'hi', '--output-format', 'stream-json', '--model', 'm1'])
        left = agy_run.build_cli_cmd('agy', 'hi', 'm1', leave_auto=True)
        self.assertIn('--settings', left)
        self.assertIn('{"agentMode":""}', left)
        self.assertIn('--dangerously-skip-permissions', left)
        custom = agy_run.build_cli_cmd('agy', 'hi', 'm1', settings='{"permissions":{}}')
        self.assertIn('{"permissions":{}}', custom)
        self.assertNotIn('--dangerously-skip-permissions', custom)

    def test_cli_run_env_syncs_real_home(self):
        import os
        with tempfile.TemporaryDirectory(prefix='pb-agy-env-') as tmp:
            root = pathlib.Path(tmp) / 'lab'
            env = agy_run.cli_run_env(root)
            self.assertEqual(env['HOME'], agy_run.real_home())
            if os.name == 'nt':
                self.assertEqual(env['USERPROFILE'], agy_run.real_home())


if __name__ == '__main__':
    unittest.main()
