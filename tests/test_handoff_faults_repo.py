"""接棒交棒 hook（Q150）的可靠性：故意弄壞，看它會不會騙人、會不會留下爛攤子。

一次回話做完，模型就少了中途看輸出、補救的機會，所以每一種壞掉都要守住同樣幾件事：
  說「已接棒完成」或設了 session 名 → origin 上的「工作中」真的是自己；
  改得成 ↗、或程式回報成功         → origin 上已改回「無（已交棒）」，本機沒有沒推的 commit；
  不管壞在哪                       → 「工作中」永遠剛好一行，再跑一次不是做完就是講明白停在哪。
壞法：每一個 git 呼叫輪流失敗、改動 repo 的呼叫輪流讓程式當場被殺、兩個 session 同時接棒、驗證失敗、換分支、忘了提交。
"""
import concurrent.futures
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

from tests.test_handoff_turn_repo import HandoffTurnTests as Base

DONE = '↗　12.23.15｜測試｜已交棒｜交棒1次'
# 假的 git：第 N 次呼叫時失敗（fail）或把叫它的程式殺掉（kill）；其他照原樣交給真的 git。
SHIM = '''#!/bin/sh
echo "$@" >> "$FAULT_LOG"
if [ "$(wc -l < "$FAULT_LOG" | tr -d ' ')" = "$FAULT_AT" ]; then
  [ "$FAULT_HOW" = kill ] && kill -9 $PPID
  echo "fault injected" >&2
  exit 1
fi
exec "%s" "$@"
'''
WRITES = re.compile(r'(?:^| )(?:add|commit|push|fetch|merge|switch) ')


class Case(Base):
    """借用同一套暫存 repo 與 hook 呼叫；原本的測試方法在下面遮掉，這裡不重跑。"""

    def runTest(self):
        pass

    def shim(self, at, how='fail'):
        folder = self.tmp / 'bin'
        folder.mkdir()
        (folder / 'git').write_text(SHIM % shutil.which('git'), encoding='utf-8')
        (folder / 'git').chmod(0o755)
        self.log = self.tmp / 'git.log'
        self.log.write_text('', encoding='utf-8')
        self.whole = self.env
        self.env = dict(self.env, PATH=str(folder) + os.pathsep + self.env['PATH'], FAULT_LOG=str(self.log),
                        FAULT_AT=str(at), FAULT_HOW=how)

    def unshim(self):
        self.env = self.whole

    def marker(self, branch='main'):
        text = self.git('show', branch + ':HANDOFF.md', cwd=self.origin)
        rows = [line.partition('：')[2] for line in text.splitlines() if '**工作中**' in line]
        self.assertEqual(len(rows), 1, rows)
        return rows[0]

    def ahead(self, branch='main'):
        self.git('fetch', '-q')
        return self.git('rev-list', '--count', 'origin/%s..HEAD' % branch) != '0'

    def close(self, claim):
        """交棒：跑程式。claim 由呼叫者給，才能在 git 壞掉時也照跑。"""
        return subprocess.run([sys.executable, '-X', 'utf8', self.PROGRAM, 'handoff', '--claim', claim, '-m', '交棒',
                               '--edit', '-', 'HANDOFF.md'], cwd=self.work, env=self.env, input='@@ 刪 - 舊待辦\n',
                              capture_output=True, text=True, encoding='utf-8')


for name in [name for name in dir(Case) if name.startswith('test')]:
    setattr(Case, name, None)


def each(function, cases, kind=Case):
    """每個情況各用自己的暫存 repo，並行跑；回傳所有失敗。"""
    def one(args):
        case = kind()
        case.setUp()
        try:
            return function(case, *args)
        except AssertionError as error:
            return '%s：%s' % (args, error)
        finally:
            case.tearDown()
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        return [problem for problem in pool.map(one, cases) if problem]


def calls(function, kind=Case):
    """不弄壞時各叫了哪些 git（用來列出要弄壞哪幾次）。"""
    case = kind()
    case.setUp()
    try:
        return function(case)
    finally:
        case.tearDown()


@unittest.skipIf(os.name == 'nt', '假的 git 是 sh 腳本；本 repo 的測試只在 macOS 跑（專用規則 7）')
class FaultTests(unittest.TestCase):
    CASE = Case

    def cases(self, function):
        lines = calls(function, self.CASE)
        self.assertGreater(len(lines), 10)
        return ([(n, 'fail') for n in range(1, len(lines) + 1)]
                + [(n, 'kill') for n, line in enumerate(lines, 1) if WRITES.search(line + ' ')])

    def test_takeover_never_claims_what_did_not_happen(self):
        def clean(case):
            case.shim(0)
            case.say('接棒')
            return case.log.read_text(encoding='utf-8').splitlines()

        def broken(case, at, how):
            case.shim(at, how)
            done = case.say('接棒') or {}
            case.unshim()
            said = 'sessionTitle' in done or '已接棒完成' in done.get('additionalContext', '')
            held = case.marker()
            case.assertFalse(said and 'Claude Code' not in held, '說接棒完成，origin 卻是「%s」' % held)
            case.say('接棒')                  # 使用者再說一次：可以停下，但不能弄出第二行或別人的標記
            if case.marker() != '無（已交棒）':
                case.assertRegex(case.who(), r'^\S+ ／ Claude Code ／ ㊣')
                case.assertIn('開工', case.marker())
        self.assertEqual(each(broken, self.cases(clean), self.CASE), [])

    def test_handoff_never_reports_done_before_it_is(self):
        def start(case):
            title = case.say('接棒')['sessionTitle']
            claim = case.who()
            case.say('交棒', session_title=title, prompt_id='p9')
            return claim

        def clean(case):
            claim = start(case)
            case.shim(0)
            case.close(claim)
            return case.log.read_text(encoding='utf-8').splitlines()

        def broken(case, at, how):
            claim = start(case)
            case.shim(at, how)
            ran = case.close(claim)
            case.unshim()
            delivered = case.marker() == '無（已交棒）' and not case.ahead()
            case.assertFalse(ran.returncode == 0 and not delivered, '回報成功但沒交出去')
            allowed = case.rename('PreToolUse', DONE, prompt_id='p9') is None
            case.assertFalse(allowed and not delivered, '沒交出去卻改得成 ↗')
            # 照原因處理後重跑同一行；前一次已套用 --edit 或已提交的，程式自己要認得或講明白。
            again = case.close(claim)
            case.assertTrue(again.returncode == 0 or '沒交棒' in again.stdout or '[git]' in again.stdout
                            or '[commit]' in again.stdout, again.stdout + again.stderr)
            case.assertTrue(case.marker() == '無（已交棒）' or case.who() == claim, case.marker())
        self.assertEqual(each(broken, self.cases(clean), self.CASE), [])


class RaceTests(unittest.TestCase):
    CASE = Case

    def setUp(self):
        self.case = self.CASE()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)

    def both(self, first, second):
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            return [f.result() or {} for f in [pool.submit(first), pool.submit(second)]]

    def check(self, answers):
        won = [one for one in answers if 'sessionTitle' in one]
        self.assertLessEqual(len(won), 1, '兩個 session 都以為自己接到了')
        if won:
            self.assertIn(won[0]['sessionTitle'], self.case.marker())
        return won

    def test_two_machines_take_over_at_once(self):
        case, other = self.case, self.CASE()
        other.tmp, other.origin, other.env = case.tmp, case.origin, case.env
        other.work = case.tmp / 'other'
        case.git('clone', '-q', str(case.origin), str(other.work), cwd=case.tmp)
        for key, value in (('user.name', 'o'), ('user.email', 'o@example.invalid')):
            other.git('config', key, value)
        won = self.check(self.both(lambda: case.say('接棒，甲的工作'), lambda: other.say('接棒，乙的工作', session_id='s2')))
        self.assertEqual(len(won), 1, '同時接棒，應該剛好一個成功')

    def test_two_sessions_in_one_folder_take_over_at_once(self):
        case = self.case
        self.check(self.both(lambda: case.say('接棒，甲的工作'), lambda: case.say('接棒，乙的工作', session_id='s2')))
        self.assertEqual(case.git('status', '--porcelain', '--untracked-files=no'), '')


class FolderLockTests(unittest.TestCase):
    def test_second_program_in_the_same_folder_stops_and_a_dead_one_leaves_no_lock(self):
        case = Case()
        case.setUp()
        self.addCleanup(case.tearDown)
        holder = subprocess.Popen([sys.executable, '-X', 'utf8', '-c', "import sys\nsys.path.insert(0, 'tools')\n"
                                   'import repo_handoff\nkept = repo_handoff.hold_folder()\nprint(bool(kept), flush=True)\n'
                                   'sys.stdin.read()'], cwd=case.work, env=case.env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(holder.stdout.readline().strip(), 'True')
            given = case.say('接棒')
            self.assertNotIn('sessionTitle', given)
            self.assertIn('[lock] 停', given['additionalContext'])
            self.assertEqual(case.marker(), '無（已交棒）')
        finally:
            holder.kill()
            holder.communicate()
        self.assertIn('sessionTitle', case.say('接棒'))


class MissedStepTests(unittest.TestCase):
    CASE = Case
    FAILED = '[verify] exit=1'

    def setUp(self):
        self.case = self.CASE()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)

    def test_failed_check_is_still_visible_when_its_output_is_long(self):
        case = self.case
        (case.work / case.CHECKS[0]).write_text(
            "import sys\nfor n in range(150): print('[FAIL] 檢查 %d ' % n + '壞' * 60)\n"
            "print('判定：未達成——150 項失敗')\nsys.exit(1)\n", encoding='utf-8')
        case.git('commit', '-qam', 'v')
        case.git('push', '-q')
        given = case.say('接棒')['additionalContext']
        self.assertLessEqual(len(given), 9500)
        failed = ('驗證沒過', '判定：未達成——150 項失敗', self.FAILED)
        for part in ((case.UNCHECKED,) if case.UNCHECKED else failed) + ('- 舊待辦：很長的一行', '開工標記已推上'):
            self.assertIn(part, given)
        if case.UNCHECKED:          # 沒跑就不能說沒過
            self.assertNotIn('驗證沒過', given)

    def test_claim_left_on_another_branch_blocks_the_handoff(self):
        case = self.case
        case.git('switch', '-q', '-c', 'feat')
        case.git('commit', '-q', '--allow-empty', '-m', 'own')     # 跟 main 同一個 commit 會自動回 main
        case.git('push', '-q', '-u', 'origin', 'feat')
        title = case.say('接棒')['sessionTitle']
        case.git('switch', '-q', 'main')
        given = case.say('交棒', session_title=title, prompt_id='p9')['additionalContext']
        self.assertIn('feat', given)
        self.assertNotIn('沒有人在做', given)
        denied = case.rename('PreToolUse', DONE, prompt_id='p9')
        self.assertIn('feat', denied['hookSpecificOutput']['permissionDecisionReason'])
        self.assertIsNone(case.rename('PostToolUse', DONE, prompt_id='p9'))
        # 分支併完、在 origin 上刪掉了，就沒有東西要收。
        case.git('push', '-q', str(case.origin), ':feat', cwd=case.origin)
        self.assertIsNone(case.rename('PreToolUse', DONE, prompt_id='p9'))

    def test_uncommitted_change_blocks_the_rename(self):
        case = self.case
        path = case.work / '.gitignore'
        path.write_text(path.read_text(encoding='utf-8') + 'x\n', encoding='utf-8')
        denied = case.rename('PreToolUse', DONE)
        self.assertIn('.gitignore', denied['hookSpecificOutput']['permissionDecisionReason'])
        case.git('checkout', '--', '.gitignore')
        (case.work / '不知道誰的.txt').write_text('x', encoding='utf-8')      # 未追蹤的不擋：可能不是這份工作的
        self.assertIsNone(case.rename('PreToolUse', DONE))

    def test_takeover_works_again_when_the_last_rename_never_happened(self):
        case = self.case
        title = case.say('接棒')['sessionTitle']
        case.say('交棒', session_title=title)
        self.assertEqual(case.finish('@@ 刪 - 舊待辦\n').returncode, 0)
        self.assertIn('sessionTitle', case.say('接棒', session_title=title) or {})
        self.assertIn('Claude Code', case.marker())

    def test_six_relays_leave_no_residue(self):
        case, title = self.case, None
        for n in range(1, 7):
            who = 's%d' % (n % 3)                                             # 三個 session 輪流，各接兩次
            name = (title or {}).get(who)
            taken = case.say('接棒', session_id=who, session_title=name)
            self.assertIn('sessionTitle', taken or {}, '第 %d 棒沒接到' % n)
            case.say('交棒', session_id=who, session_title=taken['sessionTitle'], prompt_id='p%d' % n)
            ran = case.finish('@@ 改 別的待辦%s\n別的待辦%s\n' % ('' if n == 1 else '（第 %d 棒）' % (n - 1), '（第 %d 棒）' % n))
            self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
            done = taken['sessionTitle'].replace('㊣', '↗').replace('工作中', '已交棒')
            done = re.sub(r'交棒(\d+)次', lambda m: '交棒%d次' % (int(m.group(1)) + 1), done)
            asked = {'prompt_id': 'p%d' % n}
            self.assertIsNone(case.hook('title', hook_event_name='PreToolUse', session_id=who,
                                        tool_input={'session_id': 'self', 'title': done}, **asked))
            self.assertIs(case.hook('title', hook_event_name='PostToolUse', session_id=who,
                                    tool_input={'session_id': 'self', 'title': done}, **asked)['continue'], False)
            title = dict(title or {}, **{who: done})
            self.assertEqual(case.marker(), '無（已交棒）')
        text = (case.work / 'HANDOFF.md').read_text(encoding='utf-8')
        for once in ('**工作中**', '**交接時間**', '交棒提交的驗證', '別的待辦（第 6 棒）'):
            self.assertEqual(text.count(once), 1, once)
        self.assertEqual(case.git('status', '--porcelain'), '')


del Base

if __name__ == '__main__':
    unittest.main()
