"""F14 on the real kit: the same project state gives the same session-start text on every surface.

A project is seeded from the templates in src/kit, with a local bare
origin. Each case puts the project in one state; every surface then runs its
own real wiring from its own working directory, and the decoded texts must be
identical. No tool and no model is involved: this is the wiring and adapter
layer only.
"""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from project_bootstrap import surfaces

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import build_kit  # noqa: E402


def force_rmtree(path):
    """rmtree that also removes read-only files (Git marks .git/objects read-only; Windows refuses)."""
    def retry(func, target, exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)
    shutil.rmtree(path, onexc=retry)

ALL = ('claude-code', 'codex-cli', 'codex-app', 'antigravity-cli', 'antigravity-app')
FREE = '- **工作中**：無（已交棒）\n'


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 2026-11-18 (decision v3 Q46): the signed package is archived; the deployed files
        # are the kit templates themselves, with .sh executable as a project receives them.
        cls.templates = build_kit.load_source()[1]
        # 2026-12-10: every test starts from the same seeded origin and clone, so build it once per class
        # and give each test its own copy (each test still mutates only its copy).
        cls.seed = Path(tempfile.mkdtemp())
        seeder = cls()
        seeder.tmp, seeder.env = cls.seed, cls.make_env(cls.seed)
        seeder.git('init', '-q', '--bare', '-b', 'main', str(cls.seed / 'origin.git'), cwd=cls.seed)
        seeder.work = cls.seed / 'work'
        seeder.git('clone', '-q', str(cls.seed / 'origin.git'), str(seeder.work), cwd=cls.seed)
        for relative, text in sorted(cls.templates.items()):
            target = seeder.work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode('utf-8'))
            target.chmod(0o755 if relative.endswith('.sh') else 0o644)
        seeder.handoff(FREE)
        seeder.git('add', '-A')
        seeder.git('commit', '-q', '-m', 'seed')
        seeder.git('push', '-q', '-u', 'origin', 'main')

    @classmethod
    def tearDownClass(cls):
        force_rmtree(cls.seed)

    @staticmethod
    def make_env(home):
        env = surfaces.neutral_env({'PATH': os.environ.get('PATH', os.defpath)})
        # Windows 程式要的系統變數照留（真實的工具不會拿掉）。2026-12-11：少了 SystemDrive，開場 hook 先試的
        # python3（Windows Store 空殼）在工作樹建出字面上的 %SystemDrive% 資料夾，後跑的接線多數到 1 個未追蹤檔。
        if os.name == 'nt':
            env.update({k: os.environ[k] for k in ('SystemDrive', 'SystemRoot', 'WINDIR', 'ComSpec', 'PATHEXT',
                                                   'TEMP', 'TMP', 'LOCALAPPDATA', 'APPDATA', 'USERPROFILE')
                        if k in os.environ})
        env.update({'HOME': str(home), 'HOSTNAME': 'test-host', 'GIT_CONFIG_NOSYSTEM': '1',
                    'BOOTSTRAP_VERSION_CHECK': 'off', 'LC_ALL': 'C.UTF-8',
                    'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.invalid',
                    'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.invalid'})
        return env

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(self.seed / 'origin.git', self.tmp / 'origin.git', symlinks=True)
        shutil.copytree(self.seed / 'work', self.tmp / 'work', symlinks=True)
        self.env = self.make_env(self.tmp)
        self.work = self.tmp / 'work'
        self.git('remote', 'set-url', 'origin', str(self.tmp / 'origin.git'))

    def tearDown(self):
        force_rmtree(self.tmp)

    def git(self, *args, cwd=None):
        return subprocess.run(['git', *args], cwd=cwd or self.work, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def handoff(self, line, where=None):
        (where or self.work).joinpath('HANDOFF.md').write_text(
            '# HANDOFF\n\n## Git 狀態\n\n' + line, encoding='utf-8')

    def other_clone(self):
        other = self.tmp / 'other'
        self.git('clone', '-q', str(self.tmp / 'origin.git'), str(other), cwd=self.tmp)
        return other

    def compare(self, env=None):
        result = surfaces.compare(self.work, ALL, env or self.env, subdir='docs')
        texts = {s: r['text'] for s, r in result['runs'].items()}
        self.assertTrue(result['equal'], texts)
        self.assertEqual(set(result['runs']) | set(result['unsupported']), set(ALL))
        return next(iter(texts.values()))


class RepoSurfaceTests(Fixture):
    def test_green(self):
        text = self.compare()
        self.assertIn('本機落後 origin/main 0 個 commit、領先 0 個', text)
        self.assertIn('未提交或未追蹤 0 個檔', text)
        self.assertNotIn('HANDOFF.md 跟 origin 那份不同', text)
        self.assertIn('[facts] origin 上的 HANDOFF：- **工作中**：無（已交棒）', text)
        self.assertIn('（session 名用 <time>）', text)

    def test_behind(self):
        other = self.other_clone()
        (other / 'note.txt').write_text('x\n', encoding='utf-8')
        self.git('add', 'note.txt', cwd=other)
        self.git('commit', '-q', '-m', 'ahead', cwd=other)
        self.git('push', '-q', cwd=other)
        self.assertIn('本機落後 origin/main 1 個 commit', self.compare())

    def test_dirty(self):
        (self.work / 'scratch.txt').write_text('x\n', encoding='utf-8')
        self.assertIn('未提交或未追蹤 1 個檔', self.compare())

    def test_occupied_by_another_machine(self):
        other = self.other_clone()
        self.handoff('- **工作中**：`desk-win` ／ `Codex CLI` ／ `㊣　26111201｜x｜工作中｜交棒0次`，開工\n', other)
        self.git('commit', '-q', '-am', 'busy', cwd=other)
        self.git('push', '-q', cwd=other)
        self.git('pull', '-q', '--ff-only')
        text = self.compare()
        self.assertIn('[facts] origin 上的 HANDOFF：- **工作中**：`desk-win` ／ `Codex CLI`', text)
        self.assertNotIn('HANDOFF.md 跟 origin 那份不同', text)

    def test_behind_with_newer_handoff(self):
        # Q130：還沒 pull 時本機那份 HANDOFF 是舊的，每個接線都報出這個事實
        other = self.other_clone()
        self.handoff('- **工作中**：無（已交棒）\n\n## 未完成／下一步\n\n1. 新的第一項\n', other)
        self.git('commit', '-q', '-am', 'handoff', cwd=other)
        self.git('push', '-q', cwd=other)
        text = self.compare()
        self.assertIn('本機落後 origin/main 1 個 commit', text)
        self.assertIn('本機 HANDOFF.md 跟 origin 那份不同', text)

    def test_same_machine_other_tool_with_the_same_identity_everywhere(self):
        # Since 2026-11-13 the hook prints the marker as it is and does not guess the tool;
        # a tool variable in the environment must not change what any surface sees.
        self.handoff('- **工作中**：`test-host` ／ `Codex CLI` ／ `x`，開工\n')
        self.git('commit', '-q', '-am', 'busy')
        self.git('push', '-q')
        env = dict(self.env, CLAUDECODE='1')
        self.assertEqual(self.compare(env), self.compare())

    def test_no_upstream(self):
        self.git('switch', '-q', '-c', 'feature')
        self.assertIn('origin 上沒有分支 feature', self.compare())

    def test_fetch_fails(self):
        self.git('remote', 'set-url', 'origin', str(self.tmp / 'gone.git'))
        text = self.compare()
        self.assertIn('fetch origin 失敗', text)
        self.assertIn('（fatal:', text)
        self.assertNotIn('重試', text)

    def test_fetch_lock_is_retried_once_and_reported(self):
        # 2026-12-19：背景 fetch 留下的 .lock 會擋開場 fetch；重試一次，仍失敗就印原因，不刪 .lock
        other = self.other_clone()
        (other / 'note.txt').write_text('x\n', encoding='utf-8', newline='\n')
        self.git('add', 'note.txt', cwd=other)
        self.git('commit', '-q', '-m', 'ahead', cwd=other)
        self.git('push', '-q', cwd=other)
        lock = self.work / '.git' / 'refs' / 'remotes' / 'origin' / 'main.lock'
        lock.write_text('', encoding='utf-8')
        text = self.compare()
        self.assertIn('fetch origin 失敗', text)
        self.assertIn('cannot lock', text)
        self.assertIn('等 2 秒重試過一次', text)
        self.assertTrue(lock.exists())

    def test_global_claude_skill_warning(self):
        # Decision Q28 (a): Claude Code loads ~/.claude/skills/handoff/ over the project's,
        # so the session-start check names the files that differ, on every surface alike.
        self.assertNotIn('家目錄 ~/.claude/skills/handoff/', self.compare())
        home = self.tmp / '.claude' / 'skills' / 'handoff'
        shutil.copytree(self.work / '.bootstrap' / 'handoff', home)
        self.assertNotIn('家目錄 ~/.claude/skills/handoff/', self.compare())
        (home / 'mode-b.md').write_text('# 舊版\n', encoding='utf-8')
        (home / 'mode-a-stop.md').unlink()
        (home / 'extra.md').write_text('x\n', encoding='utf-8')
        text = self.compare()
        self.assertIn('[facts] 家目錄 ~/.claude/skills/handoff/ 與本專案的 handoff skill 不同（mode-a-stop.md mode-b.md extra.md）', text)


if __name__ == '__main__':
    unittest.main()


PUSH_SURFACES = ALL + ('antigravity-ide',)


class RepoPushTests(Fixture):
    """The push reminder (3.11) on the same states; only the IDE is unsupported."""

    def unpushed(self, touch_handoff=False, busy='無（已交棒）'):
        self.commits = getattr(self, 'commits', 0) + 1
        (self.work / 'work.txt').write_text('%d\n' % self.commits, encoding='utf-8')
        if touch_handoff:
            self.handoff('- **工作中**：%s\n\n交棒\n' % busy)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'work')

    def push_compare(self, payload):
        result = surfaces.compare_push(self.work, PUSH_SURFACES, self.env, payload, subdir='docs')
        self.assertEqual(sorted(result['unsupported']), ['antigravity-ide'])
        return result

    def bash(self, command):
        return {'tool_name': 'Bash', 'tool_input': {'command': command}}

    def test_push_without_handoff_is_blocked_the_same_way(self):
        self.unpushed()
        result = self.push_compare(self.bash('git push'))
        self.assertTrue(result['equal'], result['runs'])
        self.assertEqual({r['exit'] for r in result['runs'].values()}, {2})
        self.assertIn('[handoff-check]', result['runs']['claude-code']['stderr'])

    def test_allowed_cases_are_the_same(self):
        self.unpushed()
        for payload in (self.bash('git status -sb'), dict(self.bash('git push'))):
            env = dict(self.env, HANDOFF_HOOK='off') if payload['tool_input']['command'] == 'git push' else self.env
            result = surfaces.compare_push(self.work, PUSH_SURFACES, env, payload, subdir='docs')
            self.assertTrue(result['equal'], payload)
            self.assertEqual({r['exit'] for r in result['runs'].values()}, {0})

    def test_handoff_without_a_claim_is_blocked_the_same_way(self):
        # Q144 (2026-12-23): origin is free and no commit in the push ever carried a claim.
        self.unpushed(touch_handoff=True)
        result = self.push_compare(self.bash('git push'))
        self.assertEqual(({r['exit'] for r in result['runs'].values()}, result['equal']), ({2}, True))

    def test_claim_in_the_commits_and_feature_branch_pass(self):
        self.unpushed(touch_handoff=True, busy='`desk` ／ `Codex CLI` ／ `s`')
        self.unpushed(touch_handoff=True)
        result = self.push_compare(self.bash('git push'))
        self.assertEqual(({r['exit'] for r in result['runs'].values()}, result['equal']), ({0}, True))
        self.git('switch', '-q', '-c', 'feature')
        self.unpushed()
        self.git('push', '-q', '-u', 'origin', 'feature')
        self.unpushed()
        result = self.push_compare(self.bash('git push'))
        self.assertEqual(({r['exit'] for r in result['runs'].values()}, result['equal']), ({0}, True))

    def test_non_shell_tool_mentioning_git_push_is_allowed_everywhere(self):
        # Found 2026-11-12 (decision Q27): Codex wires PreToolUse without a matcher (3.17),
        # and the hook used to match the literal text anywhere in the payload, so a patch
        # mentioning git push was blocked on Codex only. Since Q27 (a) the hook reads only
        # the command field: Codex runs it and allows, Claude Code never runs it.
        self.unpushed()
        payload = {'tool_name': 'apply_patch', 'tool_input': {'input': '*** 說明：收工再 git push\n'}}
        result = self.push_compare(payload)
        self.assertTrue(result['equal'], result['runs'])
        self.assertEqual((result['runs']['claude-code']['ran'], result['runs']['claude-code']['exit']), (False, 0))
        self.assertEqual((result['runs']['codex-cli']['ran'], result['runs']['codex-cli']['exit']), (True, 0))


class RepoProcedureTests(Fixture):
    """The instruction text and handoff skill each surface reaches, on the real kit."""

    def test_every_surface_reaches_the_same_procedure(self):
        result = surfaces.compare_procedure(self.work, ALL, self.tmp / 'home')
        self.assertEqual((result['equal'], result['differ'], result['unsupported']), (True, [], {}))
        claude, codex = result['runs']['claude-code'], result['runs']['codex-cli']
        self.assertEqual(claude['entry'], '專案 .claude/skills/handoff/SKILL.md')
        self.assertEqual(codex['entry'], '專案 .agents/skills/handoff/SKILL.md')
        self.assertEqual(sorted(codex['files']), ['SKILL.md', 'env.md', 'mode-0.md', 'mode-a-stop.md', 'mode-a.md',
                                                  'mode-b.md'])
        # Found 2026-11-12: the pointer's description had lost the mode 0 sentence and
        # three trigger words the authoritative one gained, so Codex and Antigravity
        # would not load the procedure on words that load it in Claude Code.
        self.assertIn('幫我建 HANDOFF', codex['description'])
        for surface in surfaces.AG:
            self.assertEqual(result['runs'][surface]['entry'], codex['entry'])
            self.assertLessEqual(len(result['runs'][surface]['description']), 1024)

    def test_a_stale_global_copy_is_not_the_same_procedure(self):
        # Without the project pointer Codex falls back to ~/.agents/skills/handoff/.
        shutil.rmtree(self.work / '.agents' / 'skills')
        stale = self.tmp / 'home' / '.agents' / 'skills' / 'handoff'
        shutil.copytree(self.work / '.bootstrap' / 'handoff', stale)
        (stale / 'mode-a.md').write_text('# 舊版\n', encoding='utf-8')
        result = surfaces.compare_procedure(self.work, ('claude-code', 'codex-cli', 'codex-app'), self.tmp / 'home')
        self.assertEqual((result['equal'], result['differ']), (False, ['files']))

    def test_a_different_global_claude_skill_shadows_the_project(self):
        # Measured 2026-11-12 on Claude Code 2.1.321: with a handoff skill in both
        # ~/.claude/skills/ and the project, the Skill tool loaded the home copy.
        home = self.tmp / 'home' / '.claude' / 'skills' / 'handoff'
        shutil.copytree(self.work / '.bootstrap' / 'handoff', home)
        result = surfaces.compare_procedure(self.work, ALL, self.tmp / 'home')
        self.assertTrue(result['equal'], result['differ'])
        (home / 'mode-b.md').write_text('# 別版\n', encoding='utf-8')
        result = surfaces.compare_procedure(self.work, ALL, self.tmp / 'home')
        self.assertEqual((result['equal'], result['differ']), (False, ['files']))
        self.assertEqual(result['runs']['claude-code']['entry'], '家目錄 ~/.claude/skills/handoff/SKILL.md')
