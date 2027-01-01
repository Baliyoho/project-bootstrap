"""部署出去的接棒與交棒 hook：.bootstrap/hooks/handoff-turn.sh 與 .bootstrap/handoff_turn.py（共用規則 14）。

跟本 repo 自己那一份過同樣的測試（一般情境與故意弄壞），只換檔名與專案的兩支檢查程式；下面另加範本獨有的。
macOS 與 Windows 的部署驗證都跑這支；弄壞 git 的那幾項要 sh，Windows 上沒有。
"""
import atexit
import importlib.util
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests import test_handoff_faults_repo as faults
from tests.test_handoff_turn_repo import HANDOFF, HandoffTurnTests as Shared

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
try:
    import sync_project
    from verification.common import find_bash
finally:
    sys.path.remove(str(ROOT / 'tools'))
KIT = ROOT / 'src/kit/files'
NAMES = ('.bootstrap/handoff.py', '.bootstrap/handoff_turn.py', '.bootstrap/hooks/handoff-turn.sh')
FILES = {name: KIT / (name + '.tmpl') for name in NAMES}
BRANCHED = HANDOFF.replace('- **工作中**', '- **工作分支**：%s\n- **工作中**')


def load():
    """範本的檔名多了 .tmpl，照部署後的位置擺好再載入。"""
    folder = pathlib.Path(tempfile.mkdtemp(prefix='handoff-kit-'))
    atexit.register(shutil.rmtree, folder, True)
    for name, source in FILES.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, folder / name)
    spec = importlib.util.spec_from_file_location('kit_handoff_turn', folder / '.bootstrap/handoff_turn.py')
    module = importlib.util.module_from_spec(spec)
    kept, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = kept
    return module


class KitTurnTests(Shared):
    turn, FILES = load(), FILES
    BASH = find_bash() or 'bash'        # Windows 的 PATH 上第一個 bash 可能是 WSL
    HOOK, PROGRAM = '.bootstrap/hooks/handoff-turn.sh', '.bootstrap/handoff.py'
    CHECKS = ('tools/verify_state.py', 'tools/check_system.py')

    def run_tool(self, *args, **more):
        return subprocess.run([sys.executable, '-X', 'utf8', self.PROGRAM, *args], cwd=self.work, env=self.env,
                              capture_output=True, text=True, encoding='utf-8', **more)

    def test_output_stays_under_the_hook_limit(self):
        cut = self.turn.fit('頭\n', '長' * 20000 + '判定：最後一行', 'HANDOFF.md')
        self.assertLessEqual(len(cut), self.turn.LIMIT)
        self.assertIn('讀 HANDOFF.md', cut)
        self.assertTrue(cut.endswith('判定：最後一行'))

    def test_deployed_wiring_starts_the_hook_from_a_subfolder(self):
        """照 .claude/settings.json 裡原樣的命令、從子目錄跑：接線寫錯時 hook 會靜默失效。"""
        hooks = json.loads((KIT / '.claude/settings.json.tmpl').read_text(encoding='utf-8'))['hooks']
        def command(event):
            found = [h['command'] for g in hooks[event] for h in g['hooks'] if 'handoff-turn.sh' in h['command']]
            self.assertEqual(len(found), 1, event)
            return found[0]
        def fire(event, **data):
            data = dict({'session_id': 's1', 'prompt_id': 'p1', 'hook_event_name': event}, **data)
            done = subprocess.run([self.BASH, '-c', command(event)], cwd=self.work / 'tools', env=self.env,
                                  input=json.dumps(data, ensure_ascii=False), capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout
        self.assertEqual(fire('UserPromptSubmit', prompt='今天天氣'), '')
        self.assertIn('已接棒完成', fire('UserPromptSubmit', prompt='接棒'))
        named = {'tool_input': {'session_id': 'self', 'title': faults.DONE}}
        self.assertIn('deny', fire('PreToolUse', **named))
        self.assertEqual(fire('PostToolUse', **named), '')

    def test_upgrade_adds_the_wiring_once_and_refuses_a_home_made_one(self):
        wanted = (KIT / '.claude/settings.json.tmpl').read_text(encoding='utf-8')
        old = json.loads(wanted)
        del old['hooks']['UserPromptSubmit'], old['hooks']['PostToolUse'], old['hooks']['PreToolUse'][1]
        old['hooks']['UserPromptSubmit'] = [{'hooks': [{'type': 'command', 'command': 'echo mine'}]}]
        new, _note, problem = sync_project.merge_wiring(wanted, json.dumps(old))
        self.assertIsNone(problem)
        self.assertEqual(new.count('handoff-turn.sh'), 3)
        self.assertIn('echo mine', new)
        self.assertEqual(sync_project.merge_wiring(wanted, new), (None, None, None))      # 再升級一次不再加
        # 專案自己先接過同名腳本（試用版）：直接補會讓同一件事做兩次，要停下請人比對。
        trial = wanted.replace('.bootstrap/hooks/handoff-turn.sh', 'tools/handoff-turn.sh')
        new, _note, problem = sync_project.merge_wiring(wanted, trial)
        self.assertIsNone(new)
        self.assertIn('無法確認所有權', problem)

    def test_other_tools_get_the_steps_from_takeover(self):
        done = self.run_tool('takeover', '--claim', 'Mac ／ Codex CLI ／ s1')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for part in ('[handoff-steps]', '--claim "Mac ／ Codex CLI ／ s1"', '--edit -', '@@ 換 ', '[next] 回報寫給'):
            self.assertIn(part, done.stdout)
        self.assertNotIn('[handoff-steps]', self.run_tool('takeover').stdout)      # 只讀的沒有東西要交

    def test_takeover_prints_a_commit_command_that_works_as_is(self):
        """不讀 mode-b.md 的工具只看得到接棒印的字：照印的那一條填上訊息與檔名，就要跑完檢查並推上 origin。"""
        said = self.run_tool('takeover', '--claim', 'Mac ／ Antigravity CLI ／ s1').stdout
        printed = [line for line in said.splitlines() if '.bootstrap/handoff.py commit ' in line]
        self.assertEqual(len(printed), 1, said)
        (self.work / 'note.txt').write_text('一行\n', encoding='utf-8', newline='\n')
        words = shlex.split(printed[0].replace('<訊息>', 'docs: 加一行').replace('<檔…>', 'note.txt'))
        done = self.run_tool(*words[words.index('.bootstrap/handoff.py') + 1:])
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('[verify] tools/check_system.py --staged', done.stdout)
        self.assertEqual(self.git('show', 'origin/main:note.txt').strip(), '一行')
        self.assertNotIn('handoff.py commit ', self.run_tool('takeover').stdout)

    def test_takeover_and_handoff_let_the_project_reuse_its_last_result(self):
        """接棒與交棒跑 verify_state.py 都帶 VERIFY_STATE_REUSE，判定那一行（含沿用哪一次）寫進 HANDOFF.md。"""
        (self.work / 'tools/verify_state.py').write_text(
            "import os\nprint('判定：通過——沿用=%s' % os.environ.get('VERIFY_STATE_REUSE'))\n", encoding='utf-8')
        self.git('commit', '-qam', 'v')
        self.git('push', '-q')
        self.assertIn('沿用=1', self.say('接棒')['additionalContext'])
        ran = self.finish('@@ 刪 - 舊待辦\n')
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn('沿用=1', ran.stdout)
        self.assertIn('沿用=1', self.git('show', 'main:HANDOFF.md', cwd=self.origin))

    def test_edit_applies_all_or_nothing_and_stops_on_too_many_lines(self):
        self.say('接棒')
        path = self.work / 'HANDOFF.md'
        before = path.read_bytes()
        ran = self.finish('@@ 刪 - 舊待辦\n@@ 刪 - 沒有這一行\n')
        self.assertEqual(ran.returncode, 3)
        self.assertIn('整批沒套用', ran.stdout)
        self.assertEqual(path.read_bytes(), before)
        ran = self.finish('@@ 加 - 別的待辦\n' + '- 多一行\n' * 80)
        self.assertEqual(ran.returncode, 3)
        self.assertIn('超過 80', ran.stdout)
        self.assertNotIn('[verify]', ran.stdout)                    # 不必等測試跑完才知道
        self.assertIn('- 多一行', path.read_text(encoding='utf-8'))      # 改法留著，重跑只給要再刪減的
        script = self.tmp / 'edit.txt'                              # PowerShell 沒有 heredoc，改用檔案；可能帶 BOM
        script.write_text('@@ 換 - 舊待辦\n- 新待辦\n', encoding='utf-8-sig')
        path.write_bytes(before)
        ran = self.run_tool('handoff', '--claim', self.who(), '-m', '交棒', '--edit', str(script))
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn('- 新待辦', self.git('show', 'main:HANDOFF.md', cwd=self.origin))

    def branch(self, name, *, named, same=False):
        """在 origin 上開一條分支，本機留在 main；named：main 的「工作分支」寫不寫它。"""
        self.git('switch', '-q', '-c', name)
        if not same:
            self.git('commit', '-q', '--allow-empty', '-m', 'own')
        self.git('push', '-q', '-u', 'origin', name)
        self.git('switch', '-q', 'main')
        (self.work / 'HANDOFF.md').write_text(BRANCHED % ('`%s`' % name if named else '無。'), encoding='utf-8', newline='\n')
        self.git('commit', '-qam', 'branch')
        self.git('push', '-q')

    def current(self):
        return self.git('rev-parse', '--abbrev-ref', 'HEAD')

    def test_takeover_goes_to_the_work_branch_and_catches_up(self):
        self.branch('feat', named=True)
        self.git('push', '-q', str(self.origin), 'main:main')
        given = self.say('接棒')['additionalContext']
        self.assertIn('已從 main 換到 feat', given)
        self.assertEqual(self.current(), 'feat')
        self.assertTrue(self.busy().endswith('無（已交棒）'))              # main 沒有多一個標記
        self.assertIn('Claude Code', self.git('show', 'feat:HANDOFF.md', cwd=self.origin))

    def test_takeover_fast_forwards_when_behind(self):
        other = self.tmp / 'other'
        self.git('clone', '-q', str(self.origin), str(other), cwd=self.tmp)
        (other / 'HANDOFF.md').write_text(HANDOFF.replace('舊待辦', '別台寫的待辦'), encoding='utf-8', newline='\n')
        self.git('-c', 'user.name=o', '-c', 'user.email=o@example.invalid', 'commit', '-qam', 'news', cwd=other)
        self.git('push', '-q', cwd=other)
        given = self.say('接棒')['additionalContext']
        self.assertIn('本機原本落後 1 個 commit，已快轉', given)
        self.assertIn('別台寫的待辦', given)
        self.assertTrue(self.who())

    def test_takeover_leaves_a_merged_branch(self):
        self.branch('done', named=False, same=True)
        self.git('switch', '-q', 'done')
        self.assertIn('已從 done 換到 main', self.say('接棒')['additionalContext'])
        self.assertEqual(self.current(), 'main')
        self.assertTrue(self.who())

    def test_takeover_moves_nothing_when_something_could_be_lost(self):
        self.branch('feat', named=True)
        (self.work / '做到一半.txt').write_text('x', encoding='utf-8')
        given = self.say('接棒')
        self.assertNotIn('sessionTitle', given)
        self.assertEqual(self.current(), 'main')
        self.assertTrue((self.work / '做到一半.txt').exists())
        (self.work / '做到一半.txt').unlink()
        self.assertEqual(self.run_tool('takeover').returncode, 3)       # 只讀：不換分支，說該去哪
        self.assertEqual(self.current(), 'main')


class KitCase(KitTurnTests):
    """弄壞用的暫存專案：借 faults.Case 的工具，測試方法遮掉不重跑。"""
    shim, unshim, marker, ahead, close = (faults.Case.shim, faults.Case.unshim, faults.Case.marker,
                                          faults.Case.ahead, faults.Case.close)

    def runTest(self):
        pass


for name in [name for name in dir(KitCase) if name.startswith('test')]:
    setattr(KitCase, name, None)


if os.name != 'nt':         # 假的 git 是 sh 腳本；在 Windows 列成略過的話，部署驗證會判成未驗證
    class KitFaultTests(faults.FaultTests):
        CASE = KitCase


class KitRaceTests(faults.RaceTests):
    CASE = KitCase


class KitMissedStepTests(faults.MissedStepTests):
    CASE = KitCase
    FAILED = '[verify] tools/verify_state.py：exit=1'


del Shared

if __name__ == '__main__':
    unittest.main()
