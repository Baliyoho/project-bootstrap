"""接棒與交棒用最少回話做完的 hook（Q150）：.claude/hooks/repo-handoff-turn.sh 與 tools/handoff_turn.py。

最要緊的一條：跟接棒、交棒無關的訊息，hook 什麼都不輸出，平常的對話才不會因為它變長（省下的就是真的省）。
在暫存資料夾建有 bare origin 的 repo，照 Claude Code 的格式把 JSON 餵給 hook 腳本實跑。
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
try:
    import handoff_turn
    from verification.common import find_bash
finally:
    sys.path.remove(str(ROOT / 'tools'))
HANDOFF = '''# HANDOFF

- **交接時間**：2026-01-01 00:00（+08）
- **工作中**：無（已交棒）

## 未完成／下一步

- 舊待辦：很長的一行
- 別的待辦

## 專案驗證與期望快照

- **驗證指令**：`x`

## 懸置事項（AI 勿自行處理）

- 無
'''
FAKE_VERIFY = "import sys\nprint('判定：假的')\nsys.exit(0)\n"
QUIET = ('幫我看一下這個函式', '現在交接棒的優化成果如何？', '接棒要怎麼做？', '先查交棒那 26 秒', '接棒流程改好了',
         '接棒，只讀就好', '接棒，先不要推標記', 'readme 是不是少了基本指令？ 例如 接棒、交棒、自檢', '可以交棒了嗎', '不要交棒', '交棒了', '好，交棒了', '那邊交棒了', '你剛剛交棒的時候漏了一項，補上去')


class HandoffTurnTests(unittest.TestCase):
    """範本那一份（tests/test_handoff_kit_turn_repo.py）繼承這裡，只換下面幾項：同一套做法，兩邊過同樣的測試。"""
    turn = handoff_turn
    HOOK, PROGRAM = '.claude/hooks/repo-handoff-turn.sh', 'tools/repo_handoff.py'
    FILES = {name: ROOT / name for name in (PROGRAM, 'tools/deploy_records.py', 'tools/handoff_turn.py', HOOK)}
    CHECKS = ('tools/verify_bootstrap.py',)
    # 接棒時不跑檢查就印這句；本 repo 在 Windows 不跑（專用規則 7），範本在哪裡都跑。
    UNCHECKED = '[verify] Windows 上不跑本 repo 的驗證' if os.name == 'nt' else None
    BASH = find_bash() or 'bash'        # Windows 的 PATH 上第一個 bash 可能是 WSL

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='handoff-turn-'))
        self.origin, self.work = self.tmp / 'origin.git', self.tmp / 'work'
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.env.pop(self.turn.HOST, None)      # 從桌面 App 的對話裡跑測試時會帶著，每個 s1、s2 就變成同一個 session
        self.git('init', '-q', '--bare', '-b', 'main', str(self.origin), cwd=self.tmp)
        self.git('init', '-q', '-b', 'main', str(self.work), cwd=self.tmp)
        self.git('config', 'user.name', 't')
        self.git('config', 'user.email', 't@example.invalid')
        (self.work / 'tools').mkdir()
        for name, source in self.FILES.items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, self.work / name)
        (self.work / '.gitignore').write_text('__pycache__/\n', encoding='utf-8')
        for name in self.CHECKS:
            (self.work / name).write_text(FAKE_VERIFY, encoding='utf-8')
        (self.work / 'HANDOFF.md').write_text(HANDOFF, encoding='utf-8', newline='\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'start')
        self.git('remote', 'add', 'origin', str(self.origin))
        self.git('push', '-q', '-u', 'origin', 'main')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *args, cwd=None):
        done = subprocess.run(['git', *args], cwd=cwd or self.work, env=self.env, capture_output=True, text=True,
                              encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def hook(self, word, host=None, tool=None, **data):
        data = dict({'session_id': 's1', 'prompt_id': 'p1', 'permission_mode': 'default'}, **data)
        done = subprocess.run([self.BASH, self.HOOK, word, *([tool] if tool else [])], cwd=self.work,
                              env=dict(self.env, **({self.turn.HOST: host} if host else {})),
                              input=json.dumps(data, ensure_ascii=False), capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(not tool or done.stdout.isascii(), '其他工具的輸出只能用 ASCII')
        return json.loads(done.stdout) if done.stdout else None

    def say(self, prompt, **data):
        answer = self.hook('prompt', hook_event_name='UserPromptSubmit', prompt=prompt, **data)
        return answer and answer['hookSpecificOutput']

    def rename(self, event, title, session_id='self', **data):
        return self.hook('title', hook_event_name=event, tool_input={'session_id': session_id, 'title': title}, **data)

    def busy(self):
        text = self.git('show', 'main:HANDOFF.md', cwd=self.origin)
        return next(line for line in text.splitlines() if '**工作中**' in line)

    def who(self):
        """origin 上「工作中」的身分：機器 ／ 工具 ／ session 名，去掉開工時間。"""
        return ' ／ '.join(self.turn.rh.identity(self.busy().partition('：')[2]) or ())

    def finish(self, edit):
        return subprocess.run([sys.executable, '-X', 'utf8', self.PROGRAM, 'handoff', '--claim', self.who(), '-m', '交棒',
                               '--edit', '-', 'HANDOFF.md'], cwd=self.work, env=self.env, input=edit,
                              capture_output=True, text=True, encoding='utf-8')

    def test_unrelated_messages_add_nothing_to_the_conversation(self):
        before = self.git('rev-parse', 'main', cwd=self.origin)
        for prompt in QUIET:
            with self.subTest(prompt=prompt):
                self.assertIsNone(self.say(prompt))
        self.assertIsNone(self.say('接棒', permission_mode='plan'))
        self.assertIsNone(self.rename('PreToolUse', '㊣　12.23.15｜改名｜工作中｜交棒0次'))
        self.assertEqual(self.git('rev-parse', 'main', cwd=self.origin), before)

    def test_ways_of_asking_for_a_handoff(self):
        for prompt, alone in (('交棒', True), ('交棒吧', True), ('那就交棒吧', True), ('可以交棒了', True), ('好，交棒', False),
                              ('可以，寫進去，然後交棒', False)):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.turn.classify(prompt), ('handoff', alone))

    def test_takeover_claims_names_the_session_and_gives_everything(self):
        given = self.say('接棒')
        self.assertRegex(given['sessionTitle'], r'^㊣　\d\d\.\d\d\.\d\d｜待指派｜工作中｜交棒0次$')
        self.assertTrue(self.who().endswith(' ／ Claude Code ／ ' + given['sessionTitle']), self.busy())
        self.assertIn('開工', self.busy())
        for part in ('- 舊待辦：很長的一行', self.UNCHECKED or '判定：假的', '不呼叫工具', 'session：' + given['sessionTitle']):
            self.assertIn(part, given['additionalContext'])
        # 前兩段由 hook 自己給，不重複放；CLI 沒有改名工具，不叫模型去找
        for part in ('[handoff-steps]', '[next]', self.turn.RENAME):
            self.assertNotIn(part, given['additionalContext'])
        self.assertIsNone(self.say('接棒'))              # 已經接過棒：不再推一次

    def test_takeover_with_work_goes_straight_to_it(self):
        given = self.say('接棒，修登入錯誤')
        self.assertIn('｜修登入錯誤｜工作中｜', given['sessionTitle'])
        self.assertIn('還交代了工作，直接開始做', given['additionalContext'])
        self.assertNotIn('不呼叫工具', given['additionalContext'])

    def test_app_takeover_only_reports_and_renames_when_work_starts(self):
        # 回報後面接著改名，App 的紀錄多半只剩約 100 字的摘要（2027-01-01），所以那一輪不叫工具；
        # hook 設的名稱在 App 會變半形、也不會送到手機，所以要交代之後順便再設一次。
        given = self.say('接棒', host='local_a')
        title, text = given['sessionTitle'], given['additionalContext']
        for part in ('這一輪只寫回報，不呼叫工具', 'session：' + title, '這一輪也不改名，等使用者交代工作', self.turn.RENAME,
                     '把 self 改成「%s」' % title, '不要為此多回一次話'):
            self.assertIn(part, text)
        self.assertLess(text.index('session：' + title), text.index(self.turn.RENAME))
        later = title.replace('待指派', '修登入')
        for event in ('PreToolUse', 'PostToolUse'):       # 改成 ㊣ 不擋，也不結束那一輪：工作還沒做
            for turn in ('p1', 'p2'):
                self.assertIsNone(self.rename(event, later, host='local_a', prompt_id=turn))
        self.assertTrue(self.who().endswith(title))                  # 標記還在，沒有被當成交棒
        self.assertIn('是本 session 推上的', self.say('交棒', host='local_a', session_title=later)['additionalContext'])

    def test_app_takeover_with_work_renames_along_the_way(self):
        given = self.say('接棒，修登入錯誤', host='local_a')
        self.assertIn('不要為此多回一次話', given['additionalContext'])
        self.assertNotIn('這一輪也不改名', given['additionalContext'])
        self.assertIsNone(self.rename('PostToolUse', given['sessionTitle'], host='local_a'))      # 工作還沒做，不能結束

    def test_half_width_name_is_set_again_after_clear(self):
        title = self.say('接棒', host='local_a')['sessionTitle']
        shown = unicodedata.normalize('NFKC', title)
        given = self.say('接棒', host='local_a', session_id='s2', session_title=shown)['additionalContext']
        self.assertIn('把 self 改成「%s」' % title, given)

    def test_takeover_leaves_someone_elses_claim_alone(self):
        path = self.work / 'HANDOFF.md'
        path.write_text(HANDOFF.replace('無（已交棒）', 'Mac ／ Codex ／ 別人'), encoding='utf-8')
        self.git('commit', '-qam', 'claim')
        self.git('push', '-q')
        given = self.say('接棒')
        self.assertNotIn('sessionTitle', given)
        self.assertIn('沒寫成開工標記', given['additionalContext'])
        self.assertTrue(self.busy().endswith('Mac ／ Codex ／ 別人'))

    def test_handoff_prompt_reads_only_and_gives_steps(self):
        title = self.say('接棒')['sessionTitle']
        before = self.git('rev-parse', 'main', cwd=self.origin)
        for prompt in ('交棒', '先交棒', '錯了，交棒', '先交棒，我不喜歡壓縮'):
            given = self.say(prompt, session_title=title)['additionalContext']
            for part in ('是本 session 推上的', '- 舊待辦：很長的一行', '--edit -', '｜已交棒｜交棒1次', '還能加 '):
                self.assertIn(part, given)
            self.assertIn('--claim "%s"' % self.who(), given)
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertEqual(self.git('rev-parse', 'main', cwd=self.origin), before)

    def filled(self, size):
        """把 HANDOFF.md 填到交棒時剛好 size 位元組：兩行大的開頭相同，要加長才分得出來。"""
        text = HANDOFF.replace('- 別的待辦\n', '- 2026-12-28 同一天的第一件：%s\n- 2026-12-28 同一天的第二件：%s\n- 別的待辦\n' % (
            '長' * 200, '長' * 100))
        left = size - len(text.encode('utf-8')) - 3
        text += '- ' + '填' * (left // 3) + 'x' * (left % 3) + '\n'
        (self.work / 'HANDOFF.md').write_text(text, encoding='utf-8', newline='\n')
        self.git('commit', '-qam', 'fill')
        self.git('push', '-q')

    def test_nearly_full_file_lists_the_size_of_each_big_line(self):
        rh = self.turn.rh
        self.filled(rh.HANDOFF_TARGET_BYTES + 300)
        title = self.say('接棒')['sessionTitle']
        given = self.say('交棒', session_title=title)['additionalContext']
        self.assertIn('至少要刪 300 位元組', given)
        text = (self.work / 'HANDOFF.md').read_text(encoding='utf-8')
        listed = re.findall(r'^(\d+) (- .*)$', given, re.M)
        self.assertEqual([int(size) for size, _ in listed], sorted((int(size) for size, _ in listed), reverse=True))
        self.assertEqual(len(listed), 3)
        self.assertNotIn('工作中', ''.join(head for _, head in listed))
        for size, head in listed:       # 照清單刪，真的就少這麼多
            after, problems = rh.apply_edits(text, '@@ 刪 %s\n' % head)
            self.assertEqual(problems, [])
            self.assertEqual(len(text.encode('utf-8')) - len(after.encode('utf-8')), int(size))

    def test_file_with_room_lists_nothing(self):
        self.filled(self.turn.rh.HANDOFF_TARGET_BYTES - self.turn.rh.HEAVY_MARGIN - 200)
        title = self.say('接棒')['sessionTitle']
        self.assertNotIn('較大的行', self.say('交棒', session_title=title)['additionalContext'])

    def test_a_little_over_the_target_still_goes_through(self):
        rh = self.turn.rh
        most = rh.HANDOFF_MAX_BYTES - rh.HANDOFF_RESERVE
        self.assertGreaterEqual(most - rh.HANDOFF_TARGET_BYTES, 800)
        self.filled(rh.HANDOFF_TARGET_BYTES)
        self.say('接棒')
        ran = self.finish('@@ 換 - 舊待辦\n- 新待辦：%s\n' % ('長' * 220))
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertTrue(self.busy().endswith('無（已交棒）'))

    def test_sent_back_for_size_says_how_far_to_cut(self):
        self.filled(self.turn.rh.HANDOFF_TARGET_BYTES)
        self.say('接棒')
        ran = self.finish('@@ 換 - 舊待辦\n- 新待辦：%s\n' % ('長' * 400))
        self.assertEqual(ran.returncode, 3)
        self.assertIn('一次刪到 %d 位元組' % self.turn.rh.HANDOFF_TARGET_BYTES, ran.stdout)
        self.assertRegex(ran.stdout, r'(?m)^1215 - 新待辦')
        self.assertEqual(self.finish('@@ 刪 - 新待辦\n').returncode, 0)

    def test_handoff_prompt_says_when_the_claim_is_not_ours(self):
        self.say('接棒')
        self.assertIn('hook 沒有本 session 的接棒紀錄', self.say('交棒', session_id='s2')['additionalContext'])

    def test_claim_is_still_ours_after_clear(self):
        # 桌面 App 的 /clear 換掉對話 ID，App 的 session 編號不變（2026-12-24）。
        title = self.say('接棒', host='local_a')['sessionTitle']
        claimed, named = self.git('rev-parse', 'main', cwd=self.origin), title.replace('待指派', '修登入')
        (self.work / '做到一半.txt').write_text('x', encoding='utf-8')
        given = self.say('接棒', host='local_a', session_id='s2', session_title=named)
        self.assertNotIn('sessionTitle', given)                                  # 名稱本來就對，不重設
        for part in ('本來就是本 session', 'session：' + named, '- 舊待辦：很長的一行', '做到一半.txt'):
            self.assertIn(part, given['additionalContext'])
        self.assertNotIn('沒寫成開工標記', given['additionalContext'])
        self.assertEqual(self.git('rev-parse', 'main', cwd=self.origin), claimed)      # 不重推
        self.assertIsNone(self.say('接棒', host='local_a', session_id='s2'))      # 這段對話已經看過，不再給一次
        (self.work / '做到一半.txt').unlink()
        self.assertIn('是本 session 推上的', self.say('交棒', host='local_a', session_id='s3')['additionalContext'])

    def test_after_clear_on_another_branch_says_where_the_claim_is(self):
        self.git('switch', '-q', '-c', 'feat')
        self.git('commit', '-q', '--allow-empty', '-m', 'own')     # 跟 main 同一個 commit 會自動回 main
        self.git('push', '-q', '-u', 'origin', 'feat')
        self.say('接棒', host='local_a')
        self.git('switch', '-q', 'main')
        given = self.say('接棒', host='local_a', session_id='s2')['additionalContext']
        self.assertIn('標記寫在分支 feat，現在卻在 main', given)
        self.assertTrue(self.busy().endswith('無（已交棒）'))                       # 沒有在 main 再推一個標記

    def test_another_app_session_does_not_get_the_claim(self):
        self.say('接棒', host='local_a')
        given = self.say('接棒', host='local_b', session_id='s2')
        self.assertNotIn('sessionTitle', given)
        self.assertIn('沒寫成開工標記', given['additionalContext'])
        self.assertIn('hook 沒有本 session 的接棒紀錄',
                      self.say('交棒', host='local_b', session_id='s2')['additionalContext'])

    def test_claim_taken_by_someone_else_after_clear_is_not_ours(self):
        self.say('接棒', host='local_a')
        other = self.tmp / 'other'
        self.git('clone', '-q', str(self.origin), str(other), cwd=self.tmp)
        path = other / 'HANDOFF.md'
        path.write_text(HANDOFF.replace('無（已交棒）', 'Mac ／ Codex ／ 別人'), encoding='utf-8')
        self.git('-c', 'user.name=o', '-c', 'user.email=o@example.invalid', 'commit', '-qam', 'claim', cwd=other)
        self.git('push', '-q', cwd=other)
        given = self.say('接棒', host='local_a', session_id='s2')['additionalContext']      # 本機的 origin 還是舊的
        self.assertNotIn('本來就是本 session', given)
        self.assertIn('沒寫成開工標記', given)

    def test_record_from_before_the_app_id_still_counts(self):
        title = self.say('接棒')['sessionTitle']                                  # 舊紀錄用對話 ID 記
        self.assertIn('是本 session 推上的',
                      self.say('交棒', host='local_a', session_title=title)['additionalContext'])

    def test_rename_waits_for_the_push_and_then_ends_the_turn(self):
        title = self.say('接棒')['sessionTitle']
        self.say('交棒', prompt_id='p9', session_title=title)
        done = '↗　12.23.15｜測試｜已交棒｜交棒1次'
        denied = self.rename('PreToolUse', done, prompt_id='p9')['hookSpecificOutput']
        self.assertEqual(denied['permissionDecision'], 'deny')
        self.assertIsNone(self.rename('PostToolUse', done, prompt_id='p9'))      # 沒推上就不能結束這一輪
        self.assertIsNone(self.rename('PreToolUse', done, session_id='local_x', prompt_id='p9'))   # 別的 session 不管
        ran = self.finish('@@ 刪 - 舊待辦\n')
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertTrue(self.busy().endswith('無（已交棒）'))
        self.assertIsNone(self.rename('PreToolUse', done, prompt_id='p9'))
        ended = self.rename('PostToolUse', done, prompt_id='p9')
        self.assertIs(ended['continue'], False)
        self.assertIn('交棒', ended['stopReason'])
        self.assertIsNone(self.rename('PostToolUse', done, prompt_id='p9'))      # 只結束一次

    def test_turn_goes_on_when_more_was_asked(self):
        title = self.say('接棒')['sessionTitle']
        self.say('先交棒，再跟我說剩什麼', prompt_id='p2', session_title=title)
        self.assertEqual(self.finish('@@ 刪 - 舊待辦\n').returncode, 0)
        self.assertIsNone(self.rename('PostToolUse', '↗　x', prompt_id='p2'))

    def test_other_tools_take_over_once_and_get_the_handoff_steps(self):
        """Codex、Antigravity：只接接棒，標記寫自己的工具名；沒有交棒的 hook，所以步驟現在就給。"""
        for word, name in (('codex', 'Codex'), ('antigravity', 'Antigravity')):
            with self.subTest(tool=word):
                # host：從 Claude Code 的殼層啟動時會繼承它的編號，不能因此當成同一個 session
                given = self.say('接棒', tool=word, host='app-1', session_id=word)
                self.assertEqual(set(given), {'hookEventName', 'additionalContext'})     # Codex 不認得的欄位會讓整段作廢
                text, claim = given['additionalContext'], self.who()
                self.assertIn(' ／ %s ／ ㊣　' % name, claim)
                self.assertTrue(claim.endswith('｜待指派｜工作中｜交棒0次'), claim)
                for part in ('hook 已接棒完成', '[handoff-steps]', '--claim "%s"' % claim, '400 字以內', '交棒0次', '別的待辦'):
                    self.assertIn(part, text)
                self.assertNotIn(self.turn.RENAME, text)
                self.assertLessEqual(len(text), self.turn.OTHER_LIMIT)
                # 同一輪每次呼叫模型前都會再問一次：標記已經是自己的，不再輸出、不再推
                before = self.git('rev-parse', 'main', cwd=self.origin)
                self.assertIsNone(self.say('接棒', tool=word, session_id=word))
                self.assertIsNone(self.say('交棒', tool=word, session_id=word))
                self.assertIsNone(self.say('今天天氣', tool=word, session_id=word))
                self.assertEqual(self.git('rev-parse', 'main', cwd=self.origin), before)
                done = self.finish('@@ 加 - 別的待辦\n- 第一次做完\n')
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                # 同一段對話再接棒：時間與主題沿用，次數加 1
                self.say('接棒', tool=word, session_id=word)
                self.assertEqual(self.who(), claim.replace('交棒0次', '交棒1次'))
                self.assertEqual(self.finish('@@ 加 - 別的待辦\n- 第二次做完\n').returncode, 0)

    def test_other_tools_leave_someone_elses_claim_alone(self):
        self.say('接棒')
        before = self.git('rev-parse', 'main', cwd=self.origin)
        text = self.say('接棒', tool='codex', session_id='other')['additionalContext']
        self.assertIn('沒寫成開工標記', text)
        self.assertNotIn('已接棒完成', text)
        self.assertEqual(self.git('rev-parse', 'main', cwd=self.origin), before)

    def test_resumed_session_keeps_its_name_and_count(self):
        self.assertEqual(self.say('接棒', session_title='↗　12.01.09｜舊主題｜已交棒｜交棒2次')['sessionTitle'],
                         '㊣　12.01.09｜舊主題｜工作中｜交棒2次')

    def test_name_rewritten_by_the_desktop_app_is_still_recognised(self):
        title = self.say('接棒')['sessionTitle']
        shown = unicodedata.normalize('NFKC', title)      # 桌面 App 實際存下來的樣子（2026-12-23）
        self.assertTrue(shown.startswith('正 '), shown)
        given = self.say('交棒', session_title=shown)['additionalContext']
        self.assertIn('↗　%s｜<主題，10 字內>｜已交棒｜交棒1次' % title[2:10], given)
        self.assertEqual(self.turn.working_title('↗ 12.01.09|舊主題|已交棒|交棒2次', ''),
                         '㊣　12.01.09｜舊主題｜工作中｜交棒2次')

    def test_free_marker_means_read_only_handoff(self):
        given = self.say('交棒', session_title='㊣　12.01.09｜舊主題｜工作中｜交棒2次')['additionalContext']
        self.assertIn('只讀交棒', given)
        self.assertIn('↗　12.01.09｜舊主題｜已交棒｜交棒2次', given)

    def transcript(self, *entries):
        """假的對話紀錄：(離現在幾分鐘, 種類, 內容)。"""
        now, lines = datetime.datetime.now(datetime.timezone.utc), ['不是 JSON 的一行 "user"']
        for minutes, kind, body in entries:
            entry = {'type': 'user', 'message': {'content': body}}
            if kind == 'compact':
                entry = {'type': 'system', 'subtype': 'compact_boundary', 'compactMetadata': {'preTokens': body}}
            elif kind != 'said':
                entry[kind] = True
            entry['timestamp'] = (now + datetime.timedelta(minutes=minutes)).isoformat().replace('+00:00', 'Z')
            lines.append(json.dumps(entry, ensure_ascii=False))
        path = self.tmp / 'talk.jsonl'
        path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        return str(path)

    def test_handoff_after_compaction_gives_the_original_record(self):
        # 閒置後對話被換成摘要，回來說交棒：模型要拿原始紀錄核對，不能只照摘要寫（2026-12-25）。
        title = self.say('接棒')['sessionTitle']
        (self.work / 'a.txt').write_text('x', encoding='utf-8')
        self.git('add', 'a.txt')
        self.git('commit', '-qm', 'feat: 這一棒做的事')
        talk = [(-60, 'said', '上一棒說的'), (1, 'said', '不要動 B 檔'), (2, 'said', [{'type': 'text', 'text': '先不要發布'}]),
                (3, 'said', [{'type': 'tool_result', 'content': '工具印的'}]), (4, 'isMeta', '系統附的'),
                (5, 'compact', 258361), (5, 'isCompactSummary', '摘要寫的'), (6, 'said', '壓縮後說的')]
        given = self.say('交棒', session_title=title, transcript_path=self.transcript(*talk))['additionalContext']
        for part in ('[壓縮]', '258361', 'feat: 這一棒做的事', '不要動 B 檔', '先不要發布', '- 舊待辦：很長的一行'):
            self.assertIn(part, given)
        self.assertLess(given.index('先不要發布'), given.index('不要動 B 檔'))      # 新的在前
        for part in ('上一棒說的', '工具印的', '系統附的', '摘要寫的', '壓縮後說的', 'chore: 接棒'):
            self.assertNotIn(part, given)

    def test_handoff_without_compaction_adds_nothing(self):
        title = self.say('接棒')['sessionTitle']
        plain = self.say('交棒', session_title=title)['additionalContext']
        for talk in (self.transcript((1, 'said', '不要動 B 檔')),                                  # 沒壓縮過
                     self.transcript((-60, 'compact', 9), (1, 'said', '不要動 B 檔')),             # 上一棒的壓縮
                     str(self.tmp / '沒有這個檔')):
            self.assertEqual(self.say('交棒', session_title=title, transcript_path=talk)['additionalContext'], plain)

    def test_long_record_is_cut_but_the_handoff_file_is_not(self):
        title = self.say('接棒')['sessionTitle']
        talk = [(1, 'said', '第 %d 件：%s' % (n, '長' * 300)) for n in range(80)] + [(2, 'compact', 9)]
        path = self.transcript(*talk)
        given = self.say('交棒', session_title=title, transcript_path=path)['additionalContext']
        self.assertLessEqual(len(given), self.turn.LIMIT)
        self.assertIn('第 79 件', given)
        self.assertRegex(given, r'更早的 \d+ 則放不下，在 ' + re.escape(path))
        self.assertIn('- 舊待辦：很長的一行', given)
        self.assertIn('--edit -', given)

    def test_output_stays_under_the_hook_limit(self):
        body = '[pending] 檔：\n### Q1 題目\n' + '長' * 9000 + '\n[deploy] 部署\n'
        kept = self.turn.fit('頭\n', body, 'HANDOFF.md')
        self.assertIn('### Q1 題目', kept)
        self.assertIn('[deploy] 部署', kept)
        self.assertLessEqual(len(kept), self.turn.LIMIT)
        cut = self.turn.fit('頭\n', '長' * 20000, 'HANDOFF.md')
        self.assertLessEqual(len(cut), self.turn.LIMIT)
        self.assertIn('讀 HANDOFF.md', cut)

    def test_broken_program_hands_the_work_back(self):
        (self.work / self.PROGRAM).write_text(
            self.FILES[self.PROGRAM].read_text(encoding='utf-8').replace('def state():', 'def state():\n    raise ValueError("壞了")\n\n\ndef _old():'),
            encoding='utf-8')
        self.assertIn('hook 沒跑完（ValueError：壞了）', self.say('交棒')['additionalContext'])


if __name__ == '__main__':
    unittest.main()
