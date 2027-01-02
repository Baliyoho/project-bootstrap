"""tools/repo_handoff.py：接棒只讀、提交逐檔且驗證不過不 commit（2026-12-10 效率改進 A3、A4）；
照專用規則 7 只在交棒提交與改到約束文件時驗證、接棒可一併寫開工標記（Q78）；
交棒一次核對標記、改回已交棒、填交接時間並提交（Q80）；交棒提交的驗證結果由程式寫進 HANDOFF.md、
寫完再驗證一次才提交；接棒寫完標記提示改名跟回報同一次送出。
提交與交棒都要 origin 上的「工作中」逐段等於 --claim、中文檔名照常提交、推送後的 fetch 失敗要講出來（2026-12-14）。

在暫存資料夾建一個有 bare origin 的 repo，放進本程式的副本與一支假的驗證器（結束碼由環境變數決定，
每次被呼叫就在 repo 外留一行紀錄），實跑各情境。
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
try:
    import repo_handoff
finally:
    sys.path.remove(str(ROOT / 'tools'))
ME = 'Mac ／ Claude Code ／ s1'
FAKE_VERIFY = '''import os, sys
log = os.environ['FAKE_VERIFY_LOG']
n = len(open(log).read().splitlines()) if os.path.exists(log) else 0
open(log, 'a').write(' '.join(sys.argv[1:]) + '\\n')
print('判定：假的')
if 'REPO_HANDOFF_SETTLED' in os.environ:     # 換過分支的記號傳進驗證器，測試套件會誤報（2026-12-28）
    sys.exit('REPO_HANDOFF_SETTLED 漏進驗證器')
codes = os.environ.get('FAKE_VERIFY_EXIT', '0').split(',')
sys.exit(int(codes[min(n, len(codes) - 1)]))
'''


class RepoHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='repo-handoff-'))
        self.origin = self.tmp / 'origin.git'
        self.work = self.tmp / 'work'
        self.log = self.tmp / 'verify.log'
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
                        FAKE_VERIFY_LOG=str(self.log), FAKE_VERIFY_EXIT='0')
        self.git(self.tmp, 'init', '-q', '--bare', '-b', 'main', str(self.origin))
        self.git(self.tmp, 'init', '-q', '-b', 'main', str(self.work))
        self.git(self.work, 'config', 'user.name', 't')
        self.git(self.work, 'config', 'user.email', 't@example.invalid')
        (self.work / 'tools').mkdir()
        for name in ('repo_handoff.py', 'deploy_records.py'):
            shutil.copy(ROOT / 'tools' / name, self.work / 'tools' / name)
        (self.work / '.gitignore').write_text('__pycache__/\n', encoding='utf-8')
        (self.work / 'tools/verify_bootstrap.py').write_text(FAKE_VERIFY, encoding='utf-8')
        (self.work / 'HANDOFF.md').write_text('- **工作中**：無（已交棒）\n', encoding='utf-8')
        self.git(self.work, 'add', '.')
        self.git(self.work, 'commit', '-qm', 'start')
        self.git(self.work, 'remote', 'add', 'origin', str(self.origin))
        self.git(self.work, 'push', '-q', '-u', 'origin', 'main')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, cwd, *args):
        done = subprocess.run(['git', *args], cwd=cwd, env=getattr(self, 'env', None),
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def run_tool(self, *args, stdin=None, **env):
        return subprocess.run([sys.executable, '-X', 'utf8', 'tools/repo_handoff.py', *args], cwd=self.work,
                              env=dict(self.env, **env), input=stdin, capture_output=True, text=True,
                              encoding='utf-8')

    def calls(self):
        return self.log.read_text(encoding='utf-8').splitlines() if self.log.exists() else []

    def test_takeover_clean_runs_verifier_once(self):
        done = self.run_tool('takeover', FAKE_VERIFY_EXIT='2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn('**工作中**：無（已交棒）', done.stdout)
        self.assertIn('[verify] exit=2', done.stdout)
        self.assertEqual(self.calls(), ['--quiet'])

    def test_takeover_dirty_skips_verifier(self):
        (self.work / 'note.txt').write_text('x', encoding='utf-8')
        done = self.run_tool('takeover')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('沒跑', done.stdout)
        self.assertEqual(self.calls(), [])

    def test_commit_pushes_only_named_files(self):
        self.claimed()
        (self.work / 'HANDOFF.md').write_text('- **工作中**：%s（開工）\n\n進度。\n' % ME, encoding='utf-8')
        (self.work / 'other.txt').write_text('not mine', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-F', '-', 'HANDOFF.md', stdin='chore: 標記\n')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.calls(), [])
        self.assertIn('沒跑驗證器', done.stdout)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), self.git(self.origin, 'rev-parse', 'main'))
        self.assertEqual(self.git(self.work, 'show', '--name-only', '--format=', 'HEAD'), 'HANDOFF.md')
        self.assertIn('?? other.txt', self.git(self.work, 'status', '--porcelain'))
        self.assertIn('**工作中**：' + ME, done.stdout)

    def test_commit_records_a_named_deleted_file(self):
        # 刪檔也要能照指定的路徑提交：git add 不存在的路徑會失敗，不指定又會被當成沒指定的 staged 檔。
        self.claimed()
        (self.work / 'gone.txt').write_text('old', encoding='utf-8')
        self.git(self.work, 'add', 'gone.txt')
        self.git(self.work, 'commit', '-qm', 'add gone')
        self.git(self.work, 'push', '-q', 'origin', 'HEAD')
        self.git(self.work, 'rm', '-q', 'gone.txt')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'gone.txt')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.git(self.work, 'show', '--name-status', '--format=', 'HEAD'), 'D\tgone.txt')
        (self.work / 'kept.txt').write_text('x', encoding='utf-8')
        self.git(self.work, 'add', 'kept.txt')
        self.git(self.work, 'commit', '-qm', 'add kept')
        self.git(self.work, 'push', '-q', 'origin', 'HEAD')
        (self.work / 'kept.txt').unlink()
        done = self.run_tool('commit', '--claim', ME, '-m', 'y', 'kept.txt')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.git(self.work, 'show', '--name-status', '--format=', 'HEAD'), 'D\tkept.txt')

    def test_mistyped_name_stops_before_anything_is_staged_or_changed(self):
        self.claimed()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        (self.work / 'good.txt').write_text('x', encoding='utf-8')
        text = (self.work / 'HANDOFF.md').read_bytes()
        for args in (('commit', '--claim', ME, '-m', 'x', 'good.txt', 'typo.txt'),
                     ('commit', '--claim', ME, '-m', 'x', 'good.txt', 'HANDOFF.m*'),
                     ('handoff', '--claim', ME, '-m', 'x', 'good.txt', 'typo.txt')):
            with self.subTest(args=args):
                done = self.run_tool(*args)
                self.assertEqual(done.returncode, 3, done.stdout)
                self.assertIn('找不到指定的檔：' + args[-1], done.stdout)
                self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), '')
                self.assertEqual((self.work / 'HANDOFF.md').read_bytes(), text)
                self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)

    def test_commit_stops_when_verifier_fails(self):
        self.claimed()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        (self.work / 'HANDOFF.md').write_text('changed\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '--verify', '-m', 'x', 'HANDOFF.md', FAKE_VERIFY_EXIT='2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged'])
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), 'HANDOFF.md')

    def test_commit_stops_on_unnamed_staged_file(self):
        self.claimed()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        (self.work / 'other.txt').write_text('staged by someone else', encoding='utf-8')
        self.git(self.work, 'add', 'other.txt')
        (self.work / 'HANDOFF.md').write_text('changed\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('other.txt', done.stdout)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)

    def test_commit_stops_when_behind(self):
        peer = self.tmp / 'peer'
        self.git(self.tmp, 'clone', '-q', str(self.origin), str(peer))
        self.git(peer, 'config', 'user.name', 't')
        self.git(peer, 'config', 'user.email', 't@example.invalid')
        (peer / 'x.txt').write_text('x', encoding='utf-8')
        self.git(peer, 'add', 'x.txt')
        self.git(peer, 'commit', '-qm', 'peer')
        self.git(peer, 'push', '-q', 'origin', 'main')
        (self.work / 'HANDOFF.md').write_text('changed\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('落後', done.stdout)
        self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), '')

    def claimed(self):
        (self.work / 'HANDOFF.md').write_text('- **工作中**：%s（開工）\n' % ME, encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'claim')
        self.git(self.work, 'push', '-q', 'origin', 'main')

    def test_commit_verifies_handoff_commit(self):
        self.claimed()
        (self.work / 'HANDOFF.md').write_text('- **工作中**：無（已交棒）\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('交棒提交', done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged'])

    def test_commit_skips_verifier_mid_session(self):
        self.claimed()
        (self.work / 'HANDOFF.md').write_text('- **工作中**：%s（開工）\n\n進度。\n' % ME, encoding='utf-8')
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'HANDOFF.md', 'notes.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.calls(), [])

    def test_commit_verifies_constraint_documents(self):
        self.claimed()
        (self.work / 'docs').mkdir()
        (self.work / 'docs/roadmap.md').write_text('期 1。\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'docs/roadmap.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('docs/roadmap.md', done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged'])

    def test_takeover_claim_writes_marker_without_second_verify(self):
        done = self.run_tool('takeover', '--claim', 'Mac ／ Claude Code ／ s1', FAKE_VERIFY_EXIT='2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(self.calls(), ['--quiet'])
        remote = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        self.assertRegex(remote, r'\*\*工作中\*\*：Mac ／ Claude Code ／ s1（開工 \d{4}-\d\d-\d\d \d\d:\d\d [+-]\d\d(:\d\d)?）')
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), self.git(self.origin, 'rev-parse', 'main'))
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')
        # 本機那份也要 LF：2026-12-11 Windows 上文字模式寫出 CRLF，驗證器「行末全 LF」判 FAIL
        self.assertNotIn(b'\r', (self.work / 'HANDOFF.md').read_bytes())
        self.assertIn('[next]', done.stdout)
        # 交棒步驟要能直接照抄：分支與 --claim 已經填好（AGENTS.md 例外 2）
        steps = done.stdout.partition('[handoff-steps]')[2]
        self.assertIn('origin/main:HANDOFF.md | grep -qF "%s"' % ME, steps)
        self.assertIn('handoff --claim "%s"' % ME, steps)
        self.assertIn(ME, remote)

    def test_takeover_claim_stops_when_someone_holds_it(self):
        self.claimed()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        done = self.run_tool('takeover', '--claim', 'Mac ／ Claude Code ／ s2')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('[claim] 沒寫', done.stdout)
        self.assertNotIn('[handoff-steps]', done.stdout)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def peer_push(self, branch, text, name='HANDOFF.md'):
        """另一台機器在 branch 推一個 commit。"""
        peer = self.tmp / 'peer'
        if not peer.exists():
            self.git(self.tmp, 'clone', '-q', str(self.origin), str(peer))
            self.git(peer, 'config', 'user.name', 't')
            self.git(peer, 'config', 'user.email', 't@example.invalid')
        self.git(peer, 'switch', '-q', '-C', branch)
        (peer / name).parent.mkdir(parents=True, exist_ok=True)
        (peer / name).write_text(text, encoding='utf-8')
        self.git(peer, 'add', name)
        self.git(peer, 'commit', '-qm', 'peer ' + branch)
        self.git(peer, 'push', '-q', 'origin', branch)

    def test_takeover_claim_fast_forwards_first(self):
        self.peer_push('main', '- 新的一行\n- **工作中**：無（已交棒）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('已快轉', done.stdout)
        self.assertEqual(self.calls(), ['--quiet'])
        remote = self.git(self.origin, 'show', 'main:HANDOFF.md')
        self.assertIn('新的一行', remote)
        self.assertIn(ME, remote)

    def test_takeover_claim_switches_to_the_work_branch(self):
        self.peer_push('feat/x', '- **工作分支**：`feat/x`（說明）\n- **工作中**：無（已交棒）\n')
        self.peer_push('main', '- **工作分支**：`feat/x`\n- **工作中**：無（已交棒）\n')
        before = self.git(self.origin, 'rev-parse', 'main')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # 開場時本機的 main 還是舊的：以 origin 那份的「工作分支」為準
        self.assertEqual(self.git(self.work, 'rev-parse', '--abbrev-ref', 'HEAD'), 'feat/x')
        self.assertIn(ME, self.git(self.origin, 'show', 'feat/x:HANDOFF.md'))
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)

    def test_takeover_claim_stops_on_missing_or_circular_work_branch(self):
        self.peer_push('main', '- **工作分支**：`feat/gone`\n- **工作中**：無（已交棒）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('換不過去', done.stdout)
        self.peer_push('feat/gone', '- **工作分支**：`main`\n- **工作中**：無（已交棒）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('又把「工作分支」寫成', done.stdout)
        self.assertEqual(self.calls(), [])
        for branch in ('main', 'feat/gone'):
            self.assertNotIn(ME, self.git(self.origin, 'show', branch + ':HANDOFF.md'))

    def on_merged_branch(self, main_text):
        """本機停在 feat/done，它已併進 origin/main；main 的 HANDOFF.md 是 main_text。"""
        self.git(self.work, 'switch', '-q', '-c', 'feat/done')
        (self.work / 'HANDOFF.md').write_text('- **工作分支**：`feat/done`\n- **工作中**：無（已交棒）\n', encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'done')
        self.git(self.work, 'push', '-q', 'origin', 'feat/done')
        self.git(self.work, 'push', '-q', 'origin', 'feat/done:main')
        self.git(self.work, 'fetch', '-q', 'origin')
        peer = self.tmp / 'peer'
        self.git(self.tmp, 'clone', '-q', str(self.origin), str(peer))
        self.git(peer, 'config', 'user.name', 't')
        self.git(peer, 'config', 'user.email', 't@example.invalid')
        (peer / 'HANDOFF.md').write_text(main_text, encoding='utf-8')
        self.git(peer, 'commit', '-qam', 'after merge', '--allow-empty')
        self.git(peer, 'push', '-q', 'origin', 'main')
        return self.git(self.origin, 'rev-parse', 'feat/done')

    def where(self):
        return self.git(self.work, 'rev-parse', '--abbrev-ref', 'HEAD')

    def test_takeover_claim_leaves_a_merged_branch_for_main(self):
        """Q152：停在已併入 main 的分支上接棒，標記要寫在 main，不能寫在那條分支。"""
        before = self.on_merged_branch('- **工作分支**：無。\n- **工作中**：無（已交棒）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('feat/done 已併入 main', done.stdout)
        self.assertEqual(self.where(), 'main')
        self.assertIn(ME, self.git(self.origin, 'show', 'main:HANDOFF.md'))
        self.assertEqual(self.git(self.origin, 'rev-parse', 'feat/done'), before)

    def test_takeover_claim_at_the_same_commit_as_main_follows_the_work_branch(self):
        """分支跟 main 停在同一個 commit：HANDOFF.md 沒寫工作分支就回 main，寫了這條就留著（2026-12-28）。"""
        for row, place in (('無。', 'main'), ('`feat/same`', 'feat/same')):
            with self.subTest(row=row):
                self.git(self.work, 'switch', '-q', 'main')
                (self.work / 'HANDOFF.md').write_text('- **工作分支**：%s\n- **工作中**：無（已交棒）\n' % row,
                                                      encoding='utf-8')
                self.git(self.work, 'commit', '-qam', 'same')
                self.git(self.work, 'push', '-q', 'origin', 'main')
                self.git(self.work, 'switch', '-q', '-C', 'feat/same')
                self.git(self.work, 'push', '-q', '--force', 'origin', 'feat/same')
                other = 'feat/same' if place == 'main' else 'main'
                before = self.git(self.origin, 'rev-parse', other)
                done = self.run_tool('takeover', '--claim', ME)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.where(), place)
                self.assertIn(ME, self.git(self.origin, 'show', place + ':HANDOFF.md'))
                self.assertEqual(self.git(self.origin, 'rev-parse', other), before)

    def test_takeover_claim_on_a_merged_branch_follows_mains_work_branch(self):
        self.on_merged_branch('- **工作分支**：`feat/next`\n- **工作中**：無（已交棒）\n')
        self.peer_push('feat/next', '- **工作分支**：`feat/next`（下一件）\n- **工作中**：無（已交棒）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.where(), 'feat/next')
        self.assertIn(ME, self.git(self.origin, 'show', 'feat/next:HANDOFF.md'))
        self.assertNotIn(ME, self.git(self.origin, 'show', 'main:HANDOFF.md'))

    def test_takeover_claim_on_a_merged_branch_stops_when_main_is_busy(self):
        self.on_merged_branch('- **工作分支**：無。\n- **工作中**：Mac ／ Codex ／ 別人（開工）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('別人', done.stdout)
        self.assertEqual(self.where(), 'feat/done')
        for branch in ('main', 'feat/done'):
            self.assertNotIn(ME, self.git(self.origin, 'show', branch + ':HANDOFF.md'))

    def test_takeover_claim_stays_when_branch_is_unmerged_dirty_or_named_by_main(self):
        # main 指定的就是這條分支（剛開、還沒有自己的 commit）：留在這裡
        self.on_merged_branch('- **工作分支**：`feat/done`\n- **工作中**：無（已交棒）\n')
        (self.work / 'note.txt').write_text('x', encoding='utf-8')
        self.assertEqual(self.run_tool('takeover', '--claim', ME).returncode, 3)
        self.assertEqual(self.where(), 'feat/done')
        (self.work / 'note.txt').unlink()
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.where(), 'feat/done')
        self.assertIn(ME, self.git(self.origin, 'show', 'feat/done:HANDOFF.md'))
        # 有還沒併進 main 的 commit：也留在這裡
        self.git(self.work, 'switch', '-q', '-c', 'feat/open')
        (self.work / 'HANDOFF.md').write_text('- **工作分支**：無\n- **工作中**：無（已交棒）\n', encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'open')
        self.git(self.work, 'push', '-q', 'origin', 'feat/open')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.where(), 'feat/open')

    def test_takeover_moves_nothing_when_unsafe_or_read_only(self):
        """別人占用、本機有未提交的檔、本機領先、沒加 --claim：不快轉、不換分支、不寫標記。"""
        before = self.git(self.work, 'rev-parse', 'HEAD')
        self.peer_push('main', '- **工作分支**：`feat/x`\n- **工作中**：無（已交棒）\n')
        self.assertEqual(self.run_tool('takeover').returncode, 3)
        (self.work / 'note.txt').write_text('x', encoding='utf-8')
        self.assertEqual(self.run_tool('takeover', '--claim', ME).returncode, 3)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)
        self.git(self.work, 'add', 'note.txt')
        self.git(self.work, 'commit', '-qm', 'local')
        ahead = self.git(self.work, 'rev-parse', 'HEAD')
        self.assertEqual(self.run_tool('takeover', '--claim', ME).returncode, 3)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), ahead)
        self.git(self.work, 'switch', '-q', '-C', 'main', before)
        self.peer_push('main', '- **工作中**：Mac ／ Codex ／ 別人（開工）\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)
        self.assertEqual(self.git(self.work, 'rev-parse', '--abbrev-ref', 'HEAD'), 'main')
        self.assertEqual(self.calls(), [])

    def test_takeover_prints_pending_questions(self):
        self.peer_push('main', '## 已登記\n\n### Q7 要不要做\n\n- **選項**：甲乙\n\n### Q8 別的\n\n- 不相干\n',
                       'docs/design/open-questions.md')
        self.peer_push('main', '- **工作中**：無（已交棒）\n\n## 懸置事項（AI 勿自行處理）\n\n- Q7：要不要做。\n')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('甲乙', done.stdout)
        self.assertNotIn('不相干', done.stdout)

    def claimed_with_stamp(self):
        (self.work / 'HANDOFF.md').write_text(
            '- **交接時間**：2000-01-01 00:00（+08）\n- **工作中**：Mac ／ Claude Code ／ s1（開工）\n', encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'claim')
        self.git(self.work, 'push', '-q', 'origin', 'main')

    def test_handoff_frees_marker_stamps_time_and_verifies(self):
        self.claimed_with_stamp()
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        done = self.run_tool('handoff', '--unchanged', '--claim', 'Mac ／ Claude Code ／ s1', '-m', 'chore: 交棒', 'notes.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('交棒提交', done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged'])
        remote = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        self.assertIn('- **工作中**：無（已交棒）', remote)
        self.assertNotIn('2000-01-01', remote)
        self.assertRegex(remote, r'- \*\*交接時間\*\*：\d{4}-\d\d-\d\d \d\d:\d\d（[+-]\d\d(:\d\d)?）')
        self.assertEqual(sorted(self.git(self.work, 'show', '--name-only', '--format=', 'HEAD').split()),
                         ['HANDOFF.md', 'notes.md'])
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def test_handoff_stops_when_marker_is_not_mine(self):
        self.claimed_with_stamp()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        text = (self.work / 'HANDOFF.md').read_text(encoding='utf-8')
        done = self.run_tool('handoff', '--claim', 'Mac ／ Codex ／ s2', '-m', 'x')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('沒交棒', done.stdout)
        self.assertEqual(self.calls(), [])
        self.assertEqual((self.work / 'HANDOFF.md').read_text(encoding='utf-8'), text)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)

    def test_handoff_stops_when_nobody_holds_it(self):
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def test_handoff_stops_when_verifier_fails(self):
        self.claimed_with_stamp()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x', FAKE_VERIFY_EXIT='1')
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged'])
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.assertIn('留在本機', done.stdout)

    def claimed_with_snapshot(self, extra=''):
        (self.work / 'HANDOFF.md').write_text(
            '- **交接時間**：2000-01-01 00:00（+08）\n- **工作中**：' + ME + '（開工）\n\n## 專案驗證與期望快照\n\n'
            '- **驗證指令**：`x`\n' + extra + '- 未驗證：無。\n', encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'claim')
        self.git(self.work, 'push', '-q', 'origin', 'main')

    def test_handoff_records_verdict_and_verifies_again(self):
        self.claimed_with_snapshot()
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged', '--quiet --staged'])
        lines = self.git(self.work, 'show', 'origin/main:HANDOFF.md').splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith('- **驗證指令**'))
        self.assertRegex(lines[at + 1], r'^- 交棒提交的驗證（`handoff` 自動填，不手寫）：\S+ \d{4}-\d\d-\d\d \d\d:\d\d'
                         r'（[+-]\d\d(:\d\d)?），`--staged` 判定：假的（\d+ 秒）$')
        self.assertEqual(lines[at + 2], '- 未驗證：無。')
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def test_handoff_replaces_old_verdict(self):
        self.claimed_with_snapshot('- 交棒提交的驗證（`handoff` 自動填，不手寫）：舊的\n')
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.assertEqual(done.returncode, 0, done.stdout)
        remote = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        self.assertNotIn('舊的', remote)
        self.assertEqual(remote.count('交棒提交的驗證'), 1)

    def test_handoff_stops_when_second_verify_fails(self):
        self.claimed_with_snapshot()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x', FAKE_VERIFY_EXIT='0,2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(self.calls(), ['--quiet --staged', '--quiet --staged'])
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)

    def reject_pushes(self, on):
        """讓 origin 拒收（模擬網路斷線或遠端拒絕）；on=False 恢復。"""
        hook = self.origin / 'hooks/pre-receive'
        if on:
            hook.write_text('#!/bin/sh\necho 模擬拒收 >&2\nexit 1\n', encoding='utf-8')
            hook.chmod(0o755)
        else:
            hook.unlink()

    def test_handoff_rerun_after_failed_push_pushes_same_commit(self):
        self.claimed_with_snapshot()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        self.reject_pushes(True)
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'chore: 交棒')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('[push] 失敗', done.stdout)
        made = self.git(self.work, 'rev-parse', 'HEAD')
        self.assertNotEqual(made, before)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.reject_pushes(False)
        again = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'chore: 交棒')
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertIn('重推', again.stdout)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), made)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), made)
        self.assertEqual(self.calls(), ['--quiet --staged', '--quiet --staged'])
        self.assertIn('- **工作中**：無（已交棒）', self.git(self.work, 'show', 'origin/main:HANDOFF.md'))
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def test_handoff_rerun_after_push_landed_reports_done(self):
        self.claimed_with_snapshot()
        self.reject_pushes(True)
        self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.reject_pushes(False)
        made = self.git(self.work, 'rev-parse', 'HEAD')
        self.git(self.work, 'push', '-q', 'origin', 'main')
        again = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertIn('已交棒完成', again.stdout)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), made)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), made)
        self.assertEqual(self.calls(), ['--quiet --staged', '--quiet --staged'])

    def test_handoff_rerun_after_failed_push_stops_when_dirty(self):
        self.claimed_with_snapshot()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        self.reject_pushes(True)
        self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.reject_pushes(False)
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        again = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x', 'notes.md')
        self.assertEqual(again.returncode, 3, again.stdout)
        self.assertIn('notes.md', again.stdout)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)

    def held_by(self, owner):
        (self.work / 'HANDOFF.md').write_text(
            '- **交接時間**：2000-01-01 00:00（+08）\n- **工作中**：%s\n' % owner, encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'held')
        self.git(self.work, 'push', '-q', 'origin', 'main')
        return self.git(self.work, 'rev-parse', 'HEAD')

    def assert_refused(self, done, before):
        self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)
        self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), '')

    def test_partial_or_blank_claim_is_not_mine(self):
        """2026-12-14：原本用字串包含比對，s1 或空白都能替 s10 交棒。"""
        before = self.held_by('Mac ／ Claude Code ／ s10（開工 2026-12-14 11:42 +08）')
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        for claim in (ME, ' ', '', 's10', 'Mac ／ Claude Code', 'Mac ／  ／ s10', 'Claude Code ／ s10 ／ Mac'):
            for command in ('handoff', 'commit'):
                with self.subTest(claim=claim, command=command):
                    self.assert_refused(self.run_tool(command, '--claim', claim, '-m', 'x', 'notes.md'), before)
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '?? notes.md')

    def test_exact_claim_is_mine_with_or_without_start_time(self):
        self.held_by('Mac ／ Claude Code ／ s10（開工 2026-12-14 11:42 +08）')
        for n, claim in enumerate(('Mac ／ Claude Code ／ s10', 'Mac／Claude Code ／ s10（開工 2026-12-14 11:42 +08）')):
            (self.work / 'notes.md').write_text(str(n), encoding='utf-8')
            done = self.run_tool('commit', '--claim', claim, '-m', 'x', 'notes.md')
            self.assertEqual(done.returncode, 0, done.stdout)

    def test_commit_stops_when_nobody_or_someone_else_holds_it(self):
        for owner in ('無（已交棒）', 'Windows ／ Codex CLI ／ s1（開工）'):
            with self.subTest(owner=owner):
                before = self.git(self.work, 'rev-parse', 'HEAD') if owner.startswith('無') else self.held_by(owner)
                (self.work / 'notes.md').write_text('x', encoding='utf-8')
                done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'notes.md')
                self.assert_refused(done, before)
                self.assertIn('[commit] 沒提交', done.stdout)

    def test_repeated_m_keeps_every_paragraph(self):
        self.claimed_with_stamp()
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'fix: 標題', '-m', 'Co-Authored-By: a', 'notes.md')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.git(self.work, 'log', '-1', '--format=%B'), 'fix: 標題\n\nCo-Authored-By: a')
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'chore: 交棒', '-m', '內文')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.git(self.work, 'log', '-1', '--format=%B'), 'chore: 交棒\n\n內文')
        done = self.run_tool('takeover', '--claim', ME, '-m', 'chore: 接棒', '-m', '內文')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.git(self.work, 'log', '-1', '--format=%B'), 'chore: 接棒\n\n內文')

    def test_message_sources_that_would_be_dropped_are_refused(self):
        self.claimed()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        for source in (['-m', 'x', '-F', '-'], ['-F', '-', '-F', '-'], ['-m', ' ']):
            with self.subTest(source=source):
                done = self.run_tool('commit', '--claim', ME, *source, 'notes.md', stdin='y\n')
                self.assertNotEqual(done.returncode, 0, done.stdout)
                self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), before)
                self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), '')

    def test_commit_requires_claim(self):
        done = self.run_tool('commit', '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 2)
        self.assertIn('--claim', done.stderr)

    def test_takeover_rejects_incomplete_claim(self):
        before = self.git(self.work, 'rev-parse', 'HEAD')
        for claim in (' ', 's1', 'Mac ／ Claude Code ／ ', '無（已交棒）'):
            with self.subTest(claim=claim):
                self.assert_refused(self.run_tool('takeover', '--claim', claim), before)

    def test_rerun_by_another_session_does_not_push_my_handoff(self):
        self.claimed_with_snapshot()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        self.reject_pushes(True)
        self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x')
        self.reject_pushes(False)
        done = self.run_tool('handoff', '--unchanged', '--claim', ME[:-1], '-m', 'x')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'main'), before)

    def test_commit_accepts_non_ascii_names(self):
        self.claimed()
        for name in ('中文.md', '資料/說明.md'):
            (self.work / name).parent.mkdir(exist_ok=True)
            (self.work / name).write_text('x', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', '中文.md', '資料')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('[staged] 中文.md、資料/說明.md', done.stdout)
        self.assertEqual(self.git(self.work, 'status', '--porcelain'), '')

    def test_push_reports_when_confirming_fetch_fails(self):
        """push 成功後 origin 就不見了（post-receive 把它改名）：照實講沒能再確認，不說成沒推上。"""
        self.claimed()
        hook = self.origin / 'hooks/post-receive'
        hook.write_text('#!/bin/sh\nmv HEAD HEAD.off\n', encoding='utf-8')
        hook.chmod(0o755)
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'notes.md')
        (self.origin / 'HEAD.off').rename(self.origin / 'HEAD')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('沒能再次確認', done.stdout)
        self.assertEqual(self.git(self.work, 'rev-parse', 'HEAD'), self.git(self.origin, 'rev-parse', 'main'))

    def test_push_stops_when_marker_is_gone(self):
        self.claimed()
        (self.work / 'HANDOFF.md').write_text('沒有那一行\n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('不是剛好一行', done.stdout)

    def test_handoff_keeps_room_for_the_next_claim(self):
        """交棒時要留空間給下一棒的開工標記：剛好在界線上可以交，多一個位元組就停、不改檔。"""
        self.claimed()
        path = self.work / 'HANDOFF.md'
        head = '- **交接時間**：舊\n- **工作中**：%s（開工 x）\n- **驗證指令**：x\n'
        room = repo_handoff.HANDOFF_MAX_BYTES - repo_handoff.HANDOFF_RESERVE
        used = len(head.replace('%s（開工 x）', repo_handoff.FREE).encode('utf-8'))
        over = head % ME + 'a' * (room - used + 1)
        path.write_text(over, encoding='utf-8', newline='\n')
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('先精簡再重跑', done.stdout)
        self.assertEqual(path.read_text(encoding='utf-8'), over)
        self.assertEqual(self.calls(), [])
        path.write_text(over[:-1], encoding='utf-8', newline='\n')
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', 'HANDOFF.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        long_claim = 'MacBook Pro ／ Claude Code ／ ㊣　12.14.12｜十個字的主題名稱喔｜工作中｜交棒10次'
        self.assertEqual(self.run_tool('takeover', '--claim', long_claim).returncode, 0)
        self.assertLessEqual(len(path.read_bytes()), repo_handoff.HANDOFF_MAX_BYTES)

    def held_handoff(self, body='- 甲：舊\n- 乙：舊\n'):
        (self.work / 'HANDOFF.md').write_text(
            '- **交接時間**：x\n- **工作中**：%s（開工 x）\n- **驗證指令**：`x`\n%s' % (ME, body), encoding='utf-8')
        self.git(self.work, 'commit', '-qam', 'claim')
        self.git(self.work, 'push', '-q')

    def test_handoff_edit_changes_the_named_lines(self):
        self.held_handoff()
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-', 'HANDOFF.md',
                             stdin='@@ 換 - 甲\n- 甲：新\n- 丙：新\n@@ 刪 - 乙\n@@ 改 丙：新\n丙：改\n')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        text = self.git(self.origin, 'show', 'main:HANDOFF.md')
        self.assertIn('- 甲：新\n- 丙：改', text)
        self.assertNotIn('乙', text)
        self.assertIn('- **工作中**：無（已交棒）', text)

    def test_handoff_edit_applies_all_or_nothing(self):
        self.held_handoff('- 甲：一\n- 甲：二\n- 乙：舊\n')
        before = (self.work / 'HANDOFF.md').read_text(encoding='utf-8')
        for script in ('@@ 刪 - 乙\n@@ 換 - 甲\n- 甲：新\n', '@@ 刪 - 沒有這行\n', '@@ 換 - 乙\n', '- 乙：新\n', ''):
            with self.subTest(script=script):
                done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-', 'HANDOFF.md', stdin=script)
                self.assertEqual(done.returncode, repo_handoff.STOP)
                self.assertIn('沒有改任何東西', done.stdout)
                self.assertEqual((self.work / 'HANDOFF.md').read_text(encoding='utf-8'), before)
        self.assertIn(ME, self.git(self.origin, 'show', 'main:HANDOFF.md'))

    def test_handoff_edit_over_the_limit_keeps_the_edit_for_the_rerun(self):
        self.held_handoff()
        big = '- 丙：' + '長' * 3400
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-', 'HANDOFF.md', stdin='@@ 加 - 甲\n%s\n' % big)
        self.assertEqual(done.returncode, repo_handoff.STOP)
        self.assertIn('--edit 已套用到本機', done.stdout)
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-', 'HANDOFF.md', stdin='@@ 換 - 丙\n- 丙：短\n')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('- 丙：短\n', self.git(self.origin, 'show', 'main:HANDOFF.md'))

    def test_handoff_stops_when_nobody_updated_the_snapshot(self):
        """標記解除了、過時的內容卻留給下一棒（範本 2027-01-02 先修，本 repo 這支同一天補上）。"""
        self.held_handoff()
        path = self.work / 'HANDOFF.md'
        before, head = path.read_bytes(), self.git(self.origin, 'rev-parse', 'main')
        (self.work / 'notes.md').write_text('x', encoding='utf-8')
        for extra in ((), ('notes.md',)):       # 交了別的檔也不算改過 HANDOFF.md
            done = self.run_tool('handoff', '--claim', ME, '-m', 'x', *extra)
            self.assertEqual(done.returncode, repo_handoff.STOP, done.stdout)
            self.assertIn('--unchanged', done.stdout)
        self.assertEqual((path.read_bytes(), self.git(self.origin, 'rev-parse', 'main'), self.calls()), (before, head, []))
        done = self.run_tool('handoff', '--unchanged', '--claim', ME, '-m', 'x', 'notes.md')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('- **工作中**：無（已交棒）', self.git(self.origin, 'show', 'main:HANDOFF.md'))

    def test_handoff_stops_until_the_author_names_this_tool(self):
        """被停下後直接加 --unchanged，過時的「交棒者」照樣留給下一棒（Q161，跟範本同一套）。"""
        self.held_handoff('- **交棒者**：Codex／Windows（舊）\n- 甲：舊\n')
        path = self.work / 'HANDOFF.md'
        before, head = path.read_bytes(), self.git(self.origin, 'rev-parse', 'main')
        for extra in ((), ('--unchanged',)):
            done = self.run_tool('handoff', '--claim', ME, '-m', 'x', *extra)
            self.assertEqual(done.returncode, repo_handoff.STOP, done.stdout)
            self.assertIn('「交棒者」沒寫這一棒的工具', done.stdout)
        self.assertEqual((path.read_bytes(), self.git(self.origin, 'rev-parse', 'main'), self.calls()), (before, head, []))
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-', stdin='@@ 換 - 甲\n- 甲：新\n')
        self.assertEqual(done.returncode, repo_handoff.STOP, done.stdout)
        self.assertIn('--edit 已套用到本機', done.stdout)
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x', '--edit', '-',
                             stdin='@@ 換 - **交棒者**\n- **交棒者**：%s／Mac\n' % repo_handoff.identity(ME)[1])
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('- 甲：新', self.git(self.origin, 'show', 'main:HANDOFF.md'))

    def test_handoff_accepts_updates_made_by_hand_or_committed_earlier(self):
        self.held_handoff()
        path = self.work / 'HANDOFF.md'
        for early in (False, True):
            with self.subTest(early=early):
                path.write_text(path.read_text(encoding='utf-8') + '- 進度 %s\n' % early, encoding='utf-8', newline='\n')
                if early:
                    done = self.run_tool('commit', '--claim', ME, '-m', 'progress', 'HANDOFF.md')
                    self.assertEqual(done.returncode, 0, done.stdout)
                done = self.run_tool('handoff', '--claim', ME, '-m', 'x')
                self.assertEqual(done.returncode, 0, done.stdout)
                self.assertEqual(self.run_tool('takeover', '--claim', ME).returncode, 0)
        # 上一棒用同一個身分更新過，不算這一棒更新過
        done = self.run_tool('handoff', '--claim', ME, '-m', 'x')
        self.assertEqual(done.returncode, repo_handoff.STOP, done.stdout)

    def test_handoff_limit_matches_checker(self):
        checker = (ROOT / 'src/kit/files/tools/check_system.py.tmpl').read_text(encoding='utf-8')
        found = re.search(r'^HANDOFF_MAX_LINES, HANDOFF_MAX_BYTES = \d+, (\d+) \* 1024$', checker, re.M)
        self.assertEqual(int(found.group(1)) * 1024, repo_handoff.HANDOFF_MAX_BYTES)

    def test_constraint_files_match_verifier(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import repo_handoff
            import verify_bootstrap
        finally:
            sys.path.remove(str(ROOT / 'tools'))
        self.assertEqual(set(repo_handoff.CONSTRAINT_FILES), set(verify_bootstrap.CONSTRAINT_REGIONS))


if __name__ == '__main__':
    unittest.main()
