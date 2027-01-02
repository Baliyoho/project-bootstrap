"""部署內容的驗證紀錄（需求 F35，Q94）：缺任一筆、結果不是通過、雜湊不同、還沒提交時，打標籤、同步與推上 main 都停下；
兩筆都通過才放行。Windows 上的 session 只能提交結果與 HANDOFF.md，接棒時只跑部署驗證。

暫存 repo 放真的 deploy_records.py、repo_handoff.py 與假的驗證器（結束碼由環境變數決定、每次被呼叫留一行紀錄）；
打標籤那一半在 test_release_repo.py。"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import deploy_records  # noqa: E402
import sync_project  # noqa: E402

ME = 'desk ／ Claude Code ／ s1'
FREE = '無（已交棒）'
VERIFY = '''import os, sys
open(os.environ['FAKE_LOG'], 'a').write(' '.join(sys.argv[1:]) + '\\n')
print('判定：假的')
sys.exit(int(os.environ.get('FAKE_EXIT', '0')))
'''
KIT = '''import pathlib, sys
same = pathlib.Path('src/kit/a.txt').read_text() == pathlib.Path('bootstrap.py').read_text()
sys.exit(0 if same else 1)
'''
# 以「在 Windows 上」的身分跑真的 repo_handoff.py。
AS_WINDOWS = ('import sys; sys.path.insert(0, "tools"); import repo_handoff; repo_handoff.WINDOWS = True; '
              'sys.exit(repo_handoff.main())')


def row(platform, digest, result='通過'):
    return {'platform': platform, 'scope': deploy_records.SCOPES[platform][0], 'bootstrap_sha256': digest,
            'result': result, 'verified_at': '2030-01-02T03:04:05+08:00'}


class Sandbox(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name).resolve()
        self.repo, self.log = self.tmp / 'repo', self.tmp / 'log'
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', FAKE_LOG=str(self.log),
                        GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid', GIT_COMMITTER_NAME='t',
                        GIT_COMMITTER_EMAIL='t@example.invalid', PYTHONDONTWRITEBYTECODE='1')
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)
        for rel, text in (('bootstrap.py', 'v1\n'), ('src/kit/a.txt', 'v1\n'), ('VERSION', '2030-01-02.1\n'),
                          ('tools/verify_bootstrap.py', VERIFY), ('tools/build_kit.py', KIT),
                          ('HANDOFF.md', '- **交接時間**：x\n- **工作中**：%s\n- **驗證指令**：x\n' % FREE)):
            self.write(rel, text)
        for name in ('deploy_records.py', 'repo_handoff.py'):
            shutil.copy(ROOT / 'tools' / name, self.repo / 'tools' / name)
        self.git('init', '-q', '-b', 'work')
        self.git('init', '-q', '--bare', str(self.tmp / 'origin.git'))
        self.git('remote', 'add', 'origin', str(self.tmp / 'origin.git'))
        self.commit()
        self.git('push', '-q', '-u', 'origin', 'work')
        self.digest = hashlib.sha256(b'v1\n').hexdigest()

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')

    def git(self, *args):
        done = subprocess.run(['git', *args], cwd=self.repo, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def commit(self):
        self.git('add', '--all')
        self.git('commit', '-q', '-m', 'x')

    def records(self, *rows, commit=True):
        self.write(deploy_records.RECORDS, json.dumps(rows, ensure_ascii=False))
        if commit:
            self.commit()

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def quiet(self, function, *args, **kw):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            return function(*args, **kw), shown.getvalue()


class MissingTests(Sandbox):
    def missing(self):
        return deploy_records.missing(self.repo)

    def test_only_two_committed_passes_of_the_same_content_are_enough(self):
        mac, win = row('macOS', self.digest), row('Windows', self.digest)
        self.assertEqual(len(self.missing()), 2)
        self.records(mac)
        self.assertIn('沒有 Windows', ''.join(self.missing()))
        self.records(win)
        self.assertIn('沒有 macOS', ''.join(self.missing()))
        self.records(mac, row('Windows', '0' * 64))
        self.assertIn('沒有 Windows', ''.join(self.missing()))
        for result in ('未達成', '未驗證'):
            self.records(mac, win, row('Windows', self.digest, result))
            self.assertIn(result, ''.join(self.missing()), '之後沒過的蓋過先前通過的')
        self.records(mac, dict(win, scope='完整驗證'))
        self.assertEqual(len(self.missing()), 1, '範圍不對的不算')
        self.records(mac, win, commit=False)
        self.assertEqual(len(self.missing()), 1, '還沒提交的不算')
        self.commit()
        self.assertEqual(self.missing(), [])
        self.assertEqual([r['platform'] for r in deploy_records.pair(self.repo)], ['macOS', 'Windows'])

    def test_changed_content_or_source_needs_new_records(self):
        self.records(row('macOS', self.digest), row('Windows', self.digest))
        self.write('docs/note.md', '只改文件\n')
        self.assertEqual(self.missing(), [])
        self.write('src/kit/a.txt', 'v2\n')
        self.assertIn('重生', ''.join(self.missing()), '來源改了還沒重生')
        self.write('bootstrap.py', 'v2\n')
        self.assertEqual(len(self.missing()), 2)

    def test_unreadable_records_stop(self):
        for text in ('{', '{}', '["x"]'):
            self.write(deploy_records.RECORDS, text)
            self.commit()
            self.assertRaises(deploy_records.Stop, self.missing)


class VerifyTests(Sandbox):
    def test_each_platform_runs_its_own_scope_and_records_it(self):
        for name, flag in (('macOS', '--full'), ('Windows', '--deployed')):
            code, shown = self.quiet(deploy_records.verify, self.repo, name)
            self.assertEqual(code, 0, shown)
            self.assertIn(flag, self.calls()[-1])
            self.commit()
        self.assertEqual(deploy_records.missing(self.repo), [])
        for item in deploy_records.committed(self.repo):
            for key in ('platform', 'scope', 'bootstrap_sha256', 'version', 'result', 'verdict', 'verified_commit',
                        'verified_at', 'environment', 'command'):
                self.assertTrue(item[key], key)
            self.assertTrue(item['command'].startswith(deploy_records.interpreter() + ' -X utf8 '), item['command'])
        for path, name in ((r'C:\Python313\python.exe', 'python'), ('/usr/bin/python3', 'python3')):
            with mock.patch.object(deploy_records.sys, 'executable', path):
                self.assertEqual(deploy_records.interpreter(), name)
        ran = len(self.calls())
        self.assertIn('沿用', self.quiet(deploy_records.verify, self.repo, 'Windows')[1])
        self.assertEqual(len(self.calls()), ran)
        self.quiet(deploy_records.verify, self.repo, 'Windows', force=True)
        self.assertEqual(len(self.calls()), ran + 1)

    def test_failures_are_recorded_and_block(self):
        for code, result in ((2, '未達成'), (1, '未驗證')):
            with mock.patch.dict(os.environ, FAKE_EXIT=str(code)):
                self.assertEqual(self.quiet(deploy_records.verify, self.repo, 'Windows')[0], code)
            self.assertEqual(deploy_records.local(self.repo)[-1]['result'], result)

    def test_no_verdict_line_is_not_a_pass(self):
        self.write('tools/verify_bootstrap.py', '')
        self.commit()
        self.assertEqual(self.quiet(deploy_records.verify, self.repo, 'Windows')[0], 1)
        self.assertEqual(deploy_records.local(self.repo)[-1]['result'], '未驗證')

    def test_dirty_tree_or_unknown_platform_is_refused(self):
        self.assertRaises(deploy_records.Stop, deploy_records.verify, self.repo, None)
        self.write('stray.txt', 'x')
        self.assertRaises(deploy_records.Stop, deploy_records.verify, self.repo, 'Windows')
        self.assertEqual(self.calls(), [])


class SyncGateTests(Sandbox):
    """真的 sync_project.py CLI 入口：缺紀錄時 --write 在碰目標之前就停，預演只提醒。"""

    def sync(self, *args):
        with mock.patch.object(sync_project.deploy_records, 'missing', lambda root: self.reasons), \
                mock.patch.object(sys, 'argv', ['sync_project.py', str(self.tmp / 'absent'), *args]):
            return self.quiet(sync_project.main)

    def test_write_is_refused_without_both_records(self):
        self.reasons = ['沒有 Windows 部署驗證的紀錄']
        code, shown = self.sync('--write', '--owner', ME)
        self.assertEqual(code, 2)
        self.assertIn('沒有寫入任何東西', shown)
        self.assertNotIn('範圍：', shown, '還沒看目標就停')
        self.assertIn('只能預演', self.sync()[1])
        self.assertIn('範圍：', self.sync()[1])
        self.reasons = []
        self.assertIn('範圍：', self.sync('--write', '--owner', ME)[1])

    def test_unreadable_records_count_as_missing(self):
        with mock.patch.object(sync_project.deploy_records, 'missing', side_effect=deploy_records.Stop('讀不懂')):
            self.assertEqual(sync_project.deploy_gate(), ['讀不懂'])


class HandoffTests(Sandbox):
    def tool(self, *args, windows=True, **env):
        start = ['-c', AS_WINDOWS] if windows else ['tools/repo_handoff.py']
        return subprocess.run([sys.executable, '-X', 'utf8', *start, *args], cwd=self.repo, capture_output=True,
                              text=True, encoding='utf-8', env=dict(self.env, **env))

    def ready(self):
        """macOS 已經驗過、交棒給 Windows。"""
        self.records(row('macOS', self.digest))
        self.git('push', '-q', 'origin', 'work')

    def test_windows_round_trip(self):
        self.ready()
        done = self.tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls(), ['--deployed --quiet'], '只跑部署驗證')
        done = self.tool('handoff', '--unchanged', '--claim', ME, '-m', 'docs: 交棒')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(set(self.calls()[1:]), {'--quiet --handoff --staged'})
        self.assertEqual(set(self.git('show', '--name-only', '--format=', 'HEAD').split()),
                         {'HANDOFF.md', deploy_records.RECORDS})
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertEqual(deploy_records.missing(self.repo), [])
        ran = len(self.calls())
        again = self.tool('takeover', '--claim', ME)
        self.assertIn('不用跑', again.stdout)
        self.assertEqual(len(self.calls()), ran, '已經通過的內容再接棒不重跑')

    def test_windows_failure_is_recorded_and_handed_back(self):
        self.ready()
        self.assertEqual(self.tool('takeover', '--claim', ME, FAKE_EXIT='2').returncode, 2)
        self.assertEqual(self.tool('handoff', '--unchanged', '--claim', ME, '-m', 'x').returncode, 0)
        self.assertIn('未達成', ''.join(deploy_records.missing(self.repo)))

    def test_windows_does_not_verify_content_that_macos_has_not_passed(self):
        done = self.tool('takeover', '--claim', ME)
        self.assertEqual((done.returncode, self.calls()), (0, []), done.stdout)
        self.assertIn('不是準備發出去的內容', done.stdout)
        self.assertEqual(self.tool('takeover').returncode, 0)

    def test_windows_commits_only_results_and_handoff(self):
        self.tool('takeover', '--claim', ME)
        before = self.git('rev-parse', 'HEAD')
        self.write('tools/new.py', 'x\n')
        for command in ('commit', 'handoff'):
            done = self.tool(command, '--claim', ME, '-m', 'x', 'tools/new.py')
            self.assertEqual(done.returncode, 3, done.stdout)
            self.assertIn('tools/new.py', done.stdout)
        self.assertEqual((self.git('rev-parse', 'HEAD'), self.git('diff', '--cached', '--name-only')), (before, ''))
        self.assertNotIn(FREE, (self.repo / 'HANDOFF.md').read_text(encoding='utf-8'), '拒絕時不改檔')
        self.write('experiments/handoff-ab/cells.json', '{}\n')
        done = self.tool('commit', '--claim', ME, '-m', 'x', 'experiments/handoff-ab/cells.json')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # 先用 git 提交了別的檔，也不能跟著推上去。
        self.git('add', 'tools/new.py')
        self.git('commit', '-q', '-m', 'sneak')
        self.assertIn('tools/new.py', self.tool('handoff', '--unchanged', '--claim', ME, '-m', 'x').stdout)

    def test_pushing_changed_content_to_main_needs_both_records(self):
        self.git('switch', '-q', '-c', 'main')
        self.git('push', '-q', '-u', 'origin', 'main')
        self.assertEqual(self.tool('takeover', '--claim', ME, windows=False).returncode, 0, '沒改部署內容就照推')
        self.write('bootstrap.py', 'v2\n')
        self.write('src/kit/a.txt', 'v2\n')
        before = self.git('rev-parse', 'origin/main')
        done = self.tool('commit', '--claim', ME, '-m', 'x', 'bootstrap.py', 'src/kit/a.txt', windows=False)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('推上 main 等於發出去', done.stdout)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/main').split()[0], before)
        digest = hashlib.sha256(b'v2\n').hexdigest()
        self.records(row('macOS', digest), row('Windows', digest), commit=False)
        done = self.tool('commit', '--claim', ME, '-m', 'x', deploy_records.RECORDS, windows=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
