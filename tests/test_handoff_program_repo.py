"""部署出去的交接程式 .bootstrap/handoff.py：接棒只讀或寫開工標記、中途提交與交棒都先核對 origin 上的
「工作中」、check_system.py --staged 不過就不提交、交棒寫驗證結果後再驗一次、push 失敗後重跑只重推。

在暫存資料夾建一個有 bare origin 的專案，放進範本的程式與兩支假的驗證程式（結束碼由環境變數決定，
每次被呼叫就在專案外留一行紀錄），實跑各情境。macOS 與 Windows 的部署驗證都跑這支。
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'src/kit/files/.bootstrap/handoff.py.tmpl'
ME = 'Mac ／ Claude Code ／ s1'
FAKE = '''import os, sys, time
name = os.path.basename(__file__)
log = os.environ['FAKE_LOG']
open(log, 'a', encoding='utf-8').write(name + ' ' + ' '.join(sys.argv[1:]) + '\\n')
key = 'FAKE_' + name.split('.')[0].upper()
codes = os.environ.get(key, '0').split(',')
n = int(os.environ.get(key + '_N', '0'))
seen = sum(1 for line in open(log, encoding='utf-8') if line.startswith(name))
print('判定：假的 %s' % name)
hold = os.environ.get('FAKE_HOLD')      # 停在驗證這一步，等測試把這個檔刪掉：用來擺出「另一支正在跑」
if hold and name == 'verify_state.py':
    open(log + '.held', 'w').close()
    while os.path.exists(hold):
        time.sleep(0.05)
sys.exit(int(codes[min(seen - 1, len(codes) - 1)]))
'''
HANDOFF = '''# HANDOFF

- **交接時間**：2026-01-01 00:00（+08）

## Git 狀態

- **工作分支**：無。
- **工作中**：無（已交棒）

## 專案驗證與期望快照

- **驗證指令**：`python -X utf8 tools/verify_state.py`
'''


class HandoffProgramTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='handoff-program-'))
        self.origin = self.tmp / 'origin.git'
        self.work = self.tmp / 'work'
        self.log = self.tmp / 'calls.log'
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', FAKE_LOG=str(self.log))
        for key in ('FAKE_VERIFY_STATE', 'FAKE_CHECK_SYSTEM'):
            self.env.pop(key, None)
        self.git(self.tmp, 'init', '-q', '--bare', '-b', 'main', str(self.origin))
        self.git(self.tmp, 'init', '-q', '-b', 'main', str(self.work))
        self.git(self.work, 'config', 'user.name', 't')
        self.git(self.work, 'config', 'user.email', 't@example.invalid')
        (self.work / '.bootstrap').mkdir()
        (self.work / 'tools').mkdir()
        shutil.copy(TEMPLATE, self.work / '.bootstrap/handoff.py')
        for name in ('verify_state.py', 'check_system.py'):
            (self.work / 'tools' / name).write_text(FAKE, encoding='utf-8')
        (self.work / '.gitignore').write_text('__pycache__/\n', encoding='utf-8')
        (self.work / 'HANDOFF.md').write_text(HANDOFF, encoding='utf-8', newline='\n')
        self.git(self.work, 'add', '.')
        self.git(self.work, 'commit', '-qm', 'start')
        self.git(self.work, 'remote', 'add', 'origin', str(self.origin))
        self.git(self.work, 'push', '-q', '-u', 'origin', 'main')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, cwd, *args, ok=True):
        done = subprocess.run(['git', *args], cwd=cwd, env=self.env, capture_output=True, text=True,
                              encoding='utf-8')
        if ok:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def run_tool(self, *args, cwd=None, stdin='', **env):
        return subprocess.run([sys.executable, '-X', 'utf8', str(self.work / '.bootstrap/handoff.py'), *args],
                              cwd=cwd or self.work, env=dict(self.env, **env), input=stdin, capture_output=True,
                              text=True, encoding='utf-8')

    def calls(self):
        return self.log.read_text(encoding='utf-8').splitlines() if self.log.exists() else []

    def origin_busy(self):
        text = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        return [line for line in text.splitlines() if '**工作中**' in line]

    def claim(self):
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.log.unlink(missing_ok=True)

    def test_takeover_read_only_runs_both_checks_and_takes_the_worse_code(self):
        done = self.run_tool('takeover', FAKE_VERIFY_STATE='1', FAKE_CHECK_SYSTEM='0')
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('**工作中**：無（已交棒）', done.stdout)
        self.assertEqual(self.calls(), ['verify_state.py ', 'check_system.py --quiet'])
        self.assertEqual(self.origin_busy(), ['- **工作中**：無（已交棒）'])

    def test_output_and_edit_input_are_utf8_without_the_utf8_flag(self):
        """Codex 在 Windows 沒帶 -X utf8 就跑，接棒印出的中文成了 cp950 亂碼（2027-01-02）：不帶也要照 UTF-8 讀寫。"""
        env = dict(self.env, PYTHONUTF8='0', PYTHONIOENCODING='cp950')

        def run(*args, given=''):
            done = subprocess.run([sys.executable, str(self.work / '.bootstrap/handoff.py'), *args], cwd=self.work,
                                  env=env, capture_output=True, input=given.encode('utf-8'))
            said = done.stdout.decode('utf-8')      # 不是 UTF-8 就在這裡失敗
            self.assertEqual(done.returncode, 0, said + done.stderr.decode('utf-8', 'replace'))
            return said

        self.assertIn('**工作中**：無（已交棒）', run('takeover', '--claim', ME))
        run('handoff', '--claim', ME, '-m', 'chore: 交棒', '--edit', '-',
            given='@@ 加 - **工作分支**\n- 备註：寫得進 cp950 沒有的字\n')
        self.assertIn('- 备註：寫得進 cp950 沒有的字', self.git(self.work, 'show', 'origin/main:HANDOFF.md'))

    def test_takeover_dirty_or_wrong_branch_skips_checks_and_claim(self):
        (self.work / 'note.txt').write_text('x', encoding='utf-8')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.calls(), [])
        (self.work / 'note.txt').unlink()
        text = HANDOFF.replace('- **工作分支**：無。', '- **工作分支**：`feature/x`')
        (self.work / 'HANDOFF.md').write_text(text, encoding='utf-8', newline='\n')
        self.git(self.work, 'commit', '-qam', 'branch')
        self.git(self.work, 'push', '-q')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('git switch feature/x', done.stdout)
        self.assertEqual(self.calls(), [])

    def test_takeover_claim_writes_marker_in_the_documented_format(self):
        done = self.run_tool('takeover', '--claim', ME, cwd=self.work / 'tools')
        self.assertEqual(done.returncode, 0, done.stdout)
        busy = self.origin_busy()
        self.assertEqual(len(busy), 1)
        self.assertTrue(busy[0].startswith('- **工作中**：`Mac` ／ `Claude Code` ／ `s1`，'), busy)
        self.assertTrue(busy[0].endswith(' 開工'), busy)
        self.assertIn('[next]', done.stdout)
        again = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertIn('已經是本 session', again.stdout)

    def test_takeover_claim_stops_when_someone_else_holds_it(self):
        text = HANDOFF.replace('無（已交棒）', '`Win` ／ `Codex CLI` ／ `s9`，2026-01-01 00:00 (+08) 開工')
        (self.work / 'HANDOFF.md').write_text(text, encoding='utf-8', newline='\n')
        self.git(self.work, 'commit', '-qam', 'other')
        self.git(self.work, 'push', '-q')
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('Win', self.origin_busy()[0])

    def start_held(self):
        """另一個 session 的接棒停在驗證那一步 → (行程, 刪掉就放行的檔)。"""
        hold = self.tmp / 'hold'
        hold.touch()
        first = subprocess.Popen([sys.executable, '-X', 'utf8', '.bootstrap/handoff.py', 'takeover', '--claim', ME],
                                 cwd=self.work, env=dict(self.env, FAKE_HOLD=str(hold)), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding='utf-8')
        self.addCleanup(first.stdout.close)
        self.addCleanup(first.wait)
        self.addCleanup(hold.unlink, missing_ok=True)
        until = time.monotonic() + 30
        while not (self.tmp / 'calls.log.held').exists():
            self.assertIsNone(first.poll(), '第一支沒停在驗證就結束了')
            self.assertLess(time.monotonic(), until, '等不到第一支跑到驗證')
            time.sleep(0.05)
        return first, hold

    def test_second_writer_in_the_same_folder_stops_until_the_first_ends(self):
        """2026-12-23：同一個資料夾同時接棒，讀到對方寫到一半的 HANDOFF.md，把空檔推上 origin。"""
        first, hold = self.start_held()
        before = self.git(self.work, 'rev-parse', 'HEAD')
        other = ME.replace('s1', 's2')
        for args in (('takeover', '--claim', other), ('commit', '--claim', other, '-m', 'x', 'HANDOFF.md'),
                     ('handoff', '--claim', other, '-m', 'x')):
            done = self.run_tool(*args)
            self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
            self.assertIn('[lock] 停', done.stdout)
        self.assertEqual((self.git(self.work, 'rev-parse', 'HEAD'), self.git(self.work, 'status', '--porcelain')), (before, ''))
        self.assertNotIn('[lock]', self.run_tool('takeover').stdout)     # 只讀的不改檔，不必等
        hold.unlink()
        said = first.communicate()[0]
        self.assertIn('[next] 開工標記已推上', said)
        self.assertIn('`s1`', self.origin_busy()[0])
        late = self.run_tool('takeover', '--claim', other)
        self.assertEqual(late.returncode, 3)
        self.assertIn('[claim] 沒寫', late.stdout)

    def test_killed_program_leaves_nothing_to_clean_up(self):
        first, hold = self.start_held()
        first.kill()
        first.wait()
        hold.unlink()
        self.assertIn('[next] 開工標記已推上', self.run_tool('takeover', '--claim', ME).stdout)

    def test_unusable_lock_file_does_not_disable_the_program(self):
        """沙箱擋 .git、檔案系統不支援檔案鎖：說一聲、照沒有鎖的時候做，不能讓整支程式停擺。"""
        (self.work / '.git/handoff-mutex').mkdir()
        done = self.run_tool('takeover', '--claim', ME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('[lock] 沒鎖上', done.stdout)
        self.assertIn('`s1`', self.origin_busy()[0])

    def test_claim_needs_machine_and_tool(self):
        for bad in ('Mac', 'Mac ／ ', 'Mac ／ ㊣　01.01.00｜x｜工作中｜交棒0次'):
            done = self.run_tool('takeover', '--claim', bad)
            self.assertEqual(done.returncode, 3, (bad, done.stdout))
        self.assertEqual(self.calls(), [])

    def test_commit_requires_my_marker(self):
        (self.work / 'a.txt').write_text('a', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'add a', 'a.txt')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), '')
        (self.work / 'a.txt').unlink()
        self.claim()
        (self.work / 'a.txt').write_text('a', encoding='utf-8')
        done = self.run_tool('commit', '--claim', 'Mac ／ Claude Code', '-m', 'add a', 'a.txt')
        self.assertEqual(done.returncode, 3, done.stdout)

    def test_commit_stages_named_files_checks_and_pushes(self):
        self.claim()
        (self.work / 'a.txt').write_text('a', encoding='utf-8')
        (self.work / 'b.txt').write_text('b', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'add a', 'a.txt')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.calls(), ['check_system.py --staged --quiet'])
        self.assertEqual(self.git(self.work, 'show', '--name-only', '--format=', 'origin/main'), 'a.txt')
        self.assertTrue((self.work / 'b.txt').exists())

    def test_commit_stops_when_check_fails_or_unnamed_file_is_staged(self):
        self.claim()
        (self.work / 'a.txt').write_text('a', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'add a', 'a.txt', FAKE_CHECK_SYSTEM='2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(self.git(self.work, 'diff', '--cached', '--name-only'), 'a.txt')
        (self.work / 'b.txt').write_text('b', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'add b', 'b.txt')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('沒指定的檔', done.stdout)

    def test_mistyped_name_stops_before_anything_is_staged_or_changed(self):
        self.claim()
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

    def test_commit_records_a_deletion_that_is_already_staged(self):
        (self.work / 'old.txt').write_text('old\n', encoding='utf-8', newline='\n')
        self.git(self.work, 'add', 'old.txt')
        self.git(self.work, 'commit', '-qm', 'add old')
        self.git(self.work, 'push', '-q')
        self.claim()
        self.git(self.work, 'rm', '-q', 'old.txt')
        done = self.run_tool('commit', '--claim', ME, '-m', 'drop old', 'old.txt')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.git(self.work, 'show', '--name-status', '--format=', 'origin/main'), 'D\told.txt')

    def test_commit_stops_on_whitespace_errors(self):
        self.claim()
        (self.work / 'a.txt').write_text('a  \n', encoding='utf-8')
        done = self.run_tool('commit', '--claim', ME, '-m', 'add a', 'a.txt')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(self.calls(), [])

    def test_handoff_frees_marker_records_result_and_checks_twice(self):
        self.claim()
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged', FAKE_VERIFY_STATE='1')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.origin_busy(), ['- **工作中**：無（已交棒）'])
        self.assertEqual(self.calls(), ['check_system.py --staged --quiet', 'verify_state.py ',
                                        'check_system.py --staged --quiet'])
        text = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        self.assertNotIn('2026-01-01 00:00', text)
        recorded = [line for line in text.splitlines() if line.startswith('- 交棒提交的驗證')]
        self.assertEqual(len(recorded), 1, text)
        self.assertIn('exit=1', recorded[0])
        self.assertIn('[next]', done.stdout)

    def test_handoff_commits_other_files_and_deletions_along_with_handoff(self):
        (self.work / 'old.txt').write_text('old\n', encoding='utf-8', newline='\n')
        self.git(self.work, 'add', 'old.txt')
        self.git(self.work, 'commit', '-qm', 'add old')
        self.git(self.work, 'push', '-q')
        self.claim()
        (self.work / 'note.txt').write_text('hello\n', encoding='utf-8', newline='\n')
        (self.work / 'old.txt').unlink()
        (self.work / 'tools/verify_state.py').write_text('print("verify_state=NOT_CONFIGURED")\n', encoding='utf-8')
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff with files', '--unchanged', 'note.txt', 'old.txt')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.origin_busy(), ['- **工作中**：無（已交棒）'])
        self.assertEqual(self.git(self.work, 'show', 'origin/main:note.txt'), 'hello')
        self.assertNotIn('old.txt', self.git(self.work, 'ls-tree', '--name-only', 'origin/main').splitlines())
        text = self.git(self.work, 'show', 'origin/main:HANDOFF.md')
        recorded = [line for line in text.splitlines() if line.startswith('- 交棒提交的驗證')]
        self.assertEqual(len(recorded), 1, text)
        self.assertIn('exit=0（沒印判定）', recorded[0])
        self.assertNotIn('（（', recorded[0])

    def test_handoff_stops_when_check_fails_and_when_not_mine(self):
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.claim()
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged', FAKE_CHECK_SYSTEM='2')
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertNotIn('無（已交棒）', self.origin_busy()[0])
        self.assertEqual(self.calls(), ['check_system.py --staged --quiet'])     # 交接檔有問題就不必等專案的測試

    def test_handoff_rerun_after_failed_push_pushes_the_same_commit(self):
        self.claim()
        hook = self.origin / 'hooks/pre-receive'
        hook.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')
        hook.chmod(0o755)
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 3, done.stdout)
        head = self.git(self.work, 'rev-parse', 'HEAD')
        hook.unlink()
        self.log.unlink(missing_ok=True)
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.git(self.work, 'rev-parse', 'origin/main'), head)
        self.assertEqual(self.calls(), [])
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('已交棒完成', done.stdout)

    def test_handoff_keeps_room_for_the_next_claim(self):
        self.claim()
        path = self.work / 'HANDOFF.md'
        path.write_text(path.read_text(encoding='utf-8') + 'x' * 9900 + '\n', encoding='utf-8', newline='\n')
        before = path.read_text(encoding='utf-8')
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(path.read_text(encoding='utf-8'), before)

    def test_handoff_stops_when_nobody_updated_the_snapshot(self):
        """Antigravity CLI 漏了 --edit，標記照樣解除，過時的內容留給下一棒（2027-01-02）。"""
        path = self.work / 'HANDOFF.md'
        self.claim()
        before, busy = path.read_bytes(), self.origin_busy()
        (self.work / 'note.txt').write_text('x\n', encoding='utf-8', newline='\n')
        for extra in ((), ('note.txt',)):       # 交了別的檔也不算改過 HANDOFF.md
            done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', *extra)
            self.assertEqual(done.returncode, 3, done.stdout)
            self.assertIn('--unchanged', done.stdout)
        self.assertEqual((path.read_bytes(), self.origin_busy(), self.calls()), (before, busy, []))
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.origin_busy(), ['- **工作中**：無（已交棒）'])

    def test_handoff_stops_until_the_author_names_this_tool(self):
        """被停下後直接加 --unchanged，過時的「交棒者」照樣留給下一棒（2027-01-02 Antigravity CLI，Q161）。"""
        path = self.work / 'HANDOFF.md'
        old = '- **交棒者**：`bootstrap.py`（還沒有 commit）'
        path.write_text(path.read_text(encoding='utf-8').replace('## Git 狀態', old + '\n\n## Git 狀態'), encoding='utf-8', newline='\n')
        self.git(self.work, 'commit', '-qam', 'author')
        self.git(self.work, 'push', '-q')
        self.claim()
        before, busy = path.read_bytes(), self.origin_busy()
        for extra in ((), ('--unchanged',)):
            done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', *extra)
            self.assertEqual(done.returncode, 3, done.stdout)
            self.assertIn('「交棒者」沒寫這一棒的工具「Claude Code」', done.stdout)
        self.assertEqual((path.read_bytes(), self.origin_busy(), self.calls()), (before, busy, []))
        # 改了別處、漏了交棒者：改法留著，再給那一條就過
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--edit', '-', stdin='@@ 加 - **工作分支**\n- 進度：新\n')
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn('--edit 已套用到本機', done.stdout)
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--edit', '-',
                             stdin='@@ 換 - **交棒者**\n- **交棒者**：claude（Mac）\n')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.origin_busy(), ['- **工作中**：無（已交棒）'])
        self.assertIn('- 進度：新', self.git(self.work, 'show', 'origin/main:HANDOFF.md'))
        # 同一個工具接著做、真的沒有要改的：--unchanged 照樣能用
        self.claim()
        self.assertEqual(self.run_tool('handoff', '--claim', ME, '-m', 'handoff', '--unchanged').returncode, 0)

    def test_handoff_accepts_updates_made_by_hand_or_committed_earlier(self):
        path = self.work / 'HANDOFF.md'
        for early in (False, True):
            with self.subTest(early=early):
                self.claim()
                path.write_text(path.read_text(encoding='utf-8') + '- 進度 %s\n' % early, encoding='utf-8', newline='\n')
                if early:
                    done = self.run_tool('commit', '--claim', ME, '-m', 'progress', 'HANDOFF.md')
                    self.assertEqual(done.returncode, 0, done.stdout)
                done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff')
                self.assertEqual(done.returncode, 0, done.stdout)
        # 上一棒用同一個身分更新過，不算這一棒更新過
        self.claim()
        done = self.run_tool('handoff', '--claim', ME, '-m', 'handoff')
        self.assertEqual(done.returncode, 3, done.stdout)

    def test_limit_matches_checker(self):
        checker = (ROOT / 'src/kit/files/tools/check_system.py.tmpl').read_text(encoding='utf-8')
        program = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn('HANDOFF_MAX_BYTES = 80, 10 * 1024', checker.replace('HANDOFF_MAX_LINES, ', ''))
        self.assertIn('HANDOFF_MAX_BYTES = 10 * 1024', program)


if __name__ == '__main__':
    unittest.main()
