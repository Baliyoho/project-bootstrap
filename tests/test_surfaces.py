"""F14: the adapters only move bytes, and compare demands identical text from every supported surface."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from project_bootstrap import capabilities as cap
from project_bootstrap import surfaces
from project_bootstrap.surfaces import AdapterError

# Fixtures moved here from the archived selftest tests on 2026-11-18 (decision v3 Q46).
SETTINGS = {'hooks': {'SessionStart': [{'hooks': [
    {'type': 'command', 'command': 'bash "$(git rev-parse --show-cdup).bootstrap/hooks/git-freshness.sh"'}]}]}}
# A tool the capability matrix does not list.
UNLISTED = 'unknown-cli'


def write(root, relative, text, mode=0o644):
    path = Path(root) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    path.chmod(mode)

def matrix(failed=None):
    """The repo matrix; ``failed`` = (tool, mechanism) marked 未達成 on this platform."""
    data = cap.read_matrix()
    if failed:
        cell = cap.cell(data, failed[0], cap.this_platform(), failed[1])
        cell.pop('note', None)
        cell.update(status='未達成', evidence='測試用')
    return data


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_antigravity_flat_handlers_and_disabled_group(self):
        handler = {'type': 'command', 'command': 'bash ../ag-wrap.sh git-freshness.sh'}
        group = {'enabled': True, 'SessionStart': [handler]}
        data = {'project-handoff': group}
        for surface in surfaces.AG:
            self.assertEqual(surfaces.session_commands(surface, data), [handler['command']])
            write(self.root, '.agents/hooks.json', json.dumps(data))
            with mock.patch('subprocess.run', return_value=mock.Mock(stdout='{}', returncode=0, stderr='')):
                with self.assertRaises(AdapterError):
                    surfaces.session_start(surface, self.root, {})
            group['enabled'] = False
            self.assertIsNone(surfaces.session_commands(surface, data))
            group['enabled'] = True

    def test_exactly_one_wired_command(self):
        write(self.root, '.claude/settings.json', json.dumps(SETTINGS))
        self.assertIn('git-freshness.sh', surfaces._command('claude-code', self.root))
        # A project's own SessionStart hook is not the check and is not run as one.
        own = {'hooks': {'SessionStart': SETTINGS['hooks']['SessionStart'] + [
            {'hooks': [{'type': 'command', 'command': 'echo project hook'}]}]}}
        write(self.root, '.claude/settings.json', json.dumps(own))
        self.assertIn('git-freshness.sh', surfaces._command('claude-code', self.root))
        twice = {'hooks': {'SessionStart': SETTINGS['hooks']['SessionStart'] * 2}}
        write(self.root, '.claude/settings.json', json.dumps(twice))
        with self.assertRaises(AdapterError):
            surfaces._command('claude-code', self.root)
        with self.assertRaises(AdapterError):
            surfaces._command('codex-cli', self.root)
        write(self.root, '.codex/hooks.json', '{')
        with self.assertRaises(AdapterError):
            surfaces._command('codex-cli', self.root)

    def test_runs_from_the_session_folder_and_passes_stdout_through(self):
        seen = []
        write(self.root, '.claude/settings.json', json.dumps(SETTINGS))
        (self.root / 'sub').mkdir()

        def fake(argv, cwd, **kwargs):
            seen.append(Path(cwd))
            return mock.Mock(returncode=0, stdout='{"x": 1}\n', stderr='')
        with mock.patch('subprocess.run', fake):
            result = surfaces.session_start('claude-code', self.root, {}, subdir='sub')
            surfaces.session_start('claude-code', self.root, {})
        self.assertEqual(seen, [self.root / 'sub', self.root])
        self.assertEqual((result['text'], result['exit']), ('{"x": 1}\n', 0))


class CompareTests(unittest.TestCase):
    def run_compare(self, results, data=None):
        calls = []

        def fake(surface, project, env, subdir=''):
            calls.append(surface)
            exit_code, text = results[surface]
            return {'exit': exit_code, 'raw': text, 'text': text}
        with mock.patch.object(surfaces, 'session_start', fake):
            out = surfaces.compare('/p', list(results), {}, data or matrix())
        return out, calls

    def test_identical_text_and_zero_exit_only(self):
        same = {'claude-code': (0, '[git-check] 全綠 2026-11-12 18:59：ok\n'),
                'codex-cli': (0, '[git-check] 全綠 2026-11-12 19:00：ok\n')}
        self.assertTrue(self.run_compare(same)[0]['equal'])
        differ = dict(same, **{'codex-cli': (0, '[git-check] 🔴 other\n')})
        self.assertFalse(self.run_compare(differ)[0]['equal'])
        failed = dict(same, **{'codex-cli': (1, same['claude-code'][1])})
        self.assertFalse(self.run_compare(failed)[0]['equal'])

    def test_matrix_missing_is_reported_not_run(self):
        # A tool the matrix does not list is reported, not run.
        results = {'claude-code': (0, 'x\n'), UNLISTED: (0, 'different\n')}
        out, calls = self.run_compare(results)
        self.assertEqual(calls, ['claude-code'])
        self.assertTrue(out['equal'])
        self.assertIn('能力表不列', out['unsupported'][UNLISTED])
        # 未驗證 is still run and compared; only 未達成 skips a listed tool.
        results = {'claude-code': (0, 'x\n'), 'codex-cli': (0, 'different\n')}
        out, calls = self.run_compare(results)
        self.assertEqual((calls, out['equal']), (['claude-code', 'codex-cli'], False))
        out, calls = self.run_compare(results, data=matrix(('codex', 'session-start-hook')))
        self.assertEqual((calls, list(out['unsupported'])), (['claude-code'], ['codex-cli']))
        self.assertIn('未達成', out['unsupported']['codex-cli'])

    def test_normalise_only_clock_readings(self):
        self.assertEqual(surfaces.normalise('全綠 2026-11-12 18:59：x ㊣　11.12.18｜y'), '全綠 <time>：x ㊣　<time>｜y')
        self.assertEqual(surfaces.normalise('落後 2026-11-12 18:59'), '落後 2026-11-12 18:59')

    def test_neutral_env_drops_tool_identity_only(self):
        env = surfaces.neutral_env({'CLAUDECODE': '1', 'CODEX_SESSION_ID': 'x', 'CODEX_VERSION': '1',
                                    'PATH': '/bin'})
        self.assertEqual(env, {'PATH': '/bin'})


if __name__ == '__main__':
    unittest.main()


PUSH_SETTINGS = {'hooks': {'PreToolUse': [{'matcher': 'Bash|PowerShell', 'hooks': [
    {'type': 'command', 'command': 'bash "$(git rev-parse --show-cdup).bootstrap/hooks/pre-push-handoff.sh"'}]}]}}
PUSH_CODEX = {'hooks': {'PreToolUse': [{'hooks': [
    {'type': 'command', 'command': 'bash "$(git rev-parse --show-cdup).bootstrap/hooks/pre-push-handoff.sh"'}]}]}}


class PushAdapterTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        write(self.root, '.claude/settings.json', json.dumps(PUSH_SETTINGS))
        write(self.root, '.codex/hooks.json', json.dumps(PUSH_CODEX))

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_one_handler_with_its_matcher(self):
        self.assertEqual(surfaces._push_handler('claude-code', self.root)[0], 'Bash|PowerShell')
        self.assertIsNone(surfaces._push_handler('codex-cli', self.root)[0])
        for broken in ({'hooks': {}}, {'hooks': {'PreToolUse': {}}}, [],
                       {'hooks': {'PreToolUse': PUSH_CODEX['hooks']['PreToolUse'] * 2}},
                       {'hooks': {'PreToolUse': [{'hooks': [{'type': 'prompt', 'command': 'pre-push-handoff.sh'}]}]}}):
            write(self.root, '.codex/hooks.json', json.dumps(broken))
            with self.assertRaises(AdapterError, msg=broken):
                surfaces._push_handler('codex-cli', self.root)
        write(self.root, '.codex/hooks.json', '{')
        with self.assertRaises(AdapterError):
            surfaces._push_handler('codex-cli', self.root)

    def test_matcher_is_a_whole_name_regex(self):
        for matcher in (None, '', '*'):
            self.assertTrue(surfaces._matches(matcher, 'apply_patch'))
        self.assertTrue(surfaces._matches('Bash|PowerShell', 'PowerShell'))
        self.assertFalse(surfaces._matches('Bash|PowerShell', 'apply_patch'))
        self.assertFalse(surfaces._matches('Bash', 'BashOutput'))

    def test_antigravity_requires_explicit_decision_without_auto_approval(self):
        group = {'enabled': True, 'PreToolUse': [{'matcher': 'run_command', 'hooks': [
            {'type': 'command', 'command': 'bash pre-push-handoff.sh'}]}]}
        write(self.root, '.agents/hooks.json', json.dumps({'project-handoff': group}))
        payload = {'tool_name': 'Bash', 'tool_input': {'command': 'git status'}}

        def run(reply):
            done = mock.Mock(returncode=0, stdout=json.dumps(reply), stderr='')
            with mock.patch('subprocess.run', return_value=done):
                return surfaces.pre_tool_use('antigravity-cli', self.root, {}, payload)

        self.assertEqual(run({'decision': 'allow'}), {'ran': True, 'exit': 0, 'stderr': ''})
        self.assertEqual(run({'decision': 'deny', 'reason': 'blocked'}),
                         {'ran': True, 'exit': 2, 'stderr': 'blocked'})
        for invalid in ({}, {'decision': 'auto_approve'}, {'decision': 'deny'},
                        {'decision': 'allow', 'overwrite': {}}, ['allow']):
            with self.assertRaises(AdapterError, msg=invalid):
                run(invalid)

    def test_skipped_by_matcher_is_not_run(self):
        calls = []

        def fake(argv, **kwargs):
            calls.append(kwargs['input'])
            return mock.Mock(returncode=2, stderr='blocked')
        with mock.patch('subprocess.run', fake):
            skipped = surfaces.pre_tool_use('claude-code', self.root, {}, {'tool_name': 'Edit'})
            ran = surfaces.pre_tool_use('codex-cli', self.root, {}, {'tool_name': 'Edit'})
        self.assertEqual(skipped, {'ran': False, 'exit': 0, 'stderr': ''})
        self.assertEqual(ran, {'ran': True, 'exit': 2, 'stderr': 'blocked'})
        self.assertEqual(json.loads(calls[0])['hook_event_name'], 'PreToolUse')

    def test_compare_push_needs_same_exit_and_stderr(self):
        def run_with(results):
            def fake(surface, project, env, payload, subdir=''):
                exit_code, stderr = results[surface]
                return {'ran': True, 'exit': exit_code, 'stderr': stderr}
            with mock.patch.object(surfaces, 'pre_tool_use', fake):
                return surfaces.compare_push('/p', list(results), {}, {}, matrix())
        self.assertTrue(run_with({'claude-code': (2, 'x'), 'codex-cli': (2, 'x')})['equal'])
        self.assertFalse(run_with({'claude-code': (2, 'x'), 'codex-cli': (0, '')})['equal'])
        self.assertFalse(run_with({'claude-code': (2, 'x'), 'codex-cli': (2, 'y')})['equal'])
        out = run_with({'claude-code': (0, ''), UNLISTED: (2, 'never run')})
        self.assertTrue(out['equal'])
        self.assertEqual(list(out['unsupported']), [UNLISTED])
        self.assertIn('能力表不列', out['unsupported'][UNLISTED])


class StderrTests(unittest.TestCase):
    def test_hook_stderr_breaks_equivalence(self):
        # Neither tool shows a SessionStart hook's stderr to the model.
        for errors, equal in (({}, True), ({'codex-cli': 'warn\n'}, False), ({'claude-code': 'warn\n'}, False)):
            def fake(surface, project, env, subdir=''):
                return {'exit': 0, 'raw': 'x\n', 'text': 'x\n', 'stderr': errors.get(surface, '')}
            with mock.patch.object(surfaces, 'session_start', fake):
                out = surfaces.compare('/p', ['claude-code', 'codex-cli'], {}, matrix())
            self.assertEqual(out['equal'], equal, errors)


AUTH = 'Triggers on 接棒、建立交接機制。'
POINTER_BODY = '**權威版：[`.bootstrap/handoff/SKILL.md`](../../../.bootstrap/handoff/SKILL.md)**\n'


def skill(description, body='# 入口\n'):
    return '---\nname: handoff\ndescription: %s\n---\n\n%s' % (description, body)


class ProcedureTests(unittest.TestCase):
    """Which instruction text and which skill files each surface reaches."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project, self.home = self.tmp / 'p', self.tmp / 'home'
        self.put('AGENTS.md', '# AGENTS\n')
        self.put('CLAUDE.md', '@AGENTS.md\n')
        self.put('.bootstrap/handoff/SKILL.md', skill(AUTH))
        self.put('.bootstrap/handoff/mode-a.md', 'A\n')
        self.put('.claude/skills/handoff/SKILL.md', skill(AUTH, POINTER_BODY))
        self.put('.agents/skills/handoff/SKILL.md', skill(AUTH, POINTER_BODY))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def put(self, relative, text, root=None):
        path = (root or self.project) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def compare(self, names=('claude-code', 'codex-cli', UNLISTED), data=None):
        return surfaces.compare_procedure(self.project, list(names), self.home, data or matrix())

    def test_pointer_is_followed(self):
        out = self.compare()
        self.assertTrue(out['equal'], out['differ'])
        codex = out['runs']['codex-cli']
        self.assertEqual(codex['entry'], '專案 .agents/skills/handoff/SKILL.md')
        self.assertEqual(codex['description'], AUTH)
        self.assertEqual(sorted(codex['files']), ['SKILL.md', 'mode-a.md'])
        self.assertEqual(codex['files']['SKILL.md'], skill(AUTH))
        self.assertEqual(codex['instructions'], '# AGENTS\n')

    def test_pointer_missing_a_trigger_differs(self):
        self.put('.agents/skills/handoff/SKILL.md', skill('Triggers on 接棒。', POINTER_BODY))
        out = self.compare()
        self.assertEqual((out['equal'], out['differ']), (False, ['description']))

    def test_pointer_needs_an_existing_target(self):
        self.put('.agents/skills/handoff/SKILL.md',
                 skill(AUTH, POINTER_BODY.replace('(../../../.bootstrap/handoff/', '(../../../.bootstrap/gone/')))
        with self.assertRaisesRegex(AdapterError, '不存在'):
            self.compare()

    def test_frontmatter_must_name_handoff(self):
        self.put('.claude/skills/handoff/SKILL.md', skill(AUTH).replace('name: handoff', 'name: other'))
        with self.assertRaisesRegex(AdapterError, 'frontmatter'):
            self.compare(['claude-code'])
        self.put('.claude/skills/handoff/SKILL.md', '# no frontmatter\n')
        with self.assertRaisesRegex(AdapterError, 'frontmatter'):
            self.compare(['claude-code'])

    def test_codex_falls_back_to_home_and_a_stale_copy_differs(self):
        shutil.rmtree(self.project / '.agents')
        self.put('.codex/skills/handoff/SKILL.md', skill(AUTH), root=self.home)
        out = self.compare(['claude-code', 'codex-cli'])
        self.assertEqual(out['runs']['codex-cli']['entry'], '家目錄 ~/.codex/skills/handoff/SKILL.md')
        self.assertEqual(out['differ'], ['files'])
        self.put('.agents/skills/handoff/SKILL.md', skill(AUTH), root=self.home)
        self.assertEqual(self.compare(['codex-cli'])['runs']['codex-cli']['entry'],
                         '家目錄 ~/.agents/skills/handoff/SKILL.md')
        # A tool the matrix does not list is reported, not read.
        self.assertIn(UNLISTED, self.compare(['claude-code', UNLISTED])['unsupported'])

    def test_claude_code_home_skill_shadows_the_project_one(self):
        # Measured on Claude Code 2.1.321 (2026-11-12): the home copy wins.
        self.put('.claude/skills/handoff/SKILL.md', skill('Triggers on 舊。'), root=self.home)
        out = self.compare(['claude-code', 'codex-cli'])
        self.assertEqual(out['runs']['claude-code']['entry'], '家目錄 ~/.claude/skills/handoff/SKILL.md')
        self.assertEqual(out['runs']['claude-code']['description'], 'Triggers on 舊。')
        self.assertEqual(out['differ'], ['description', 'files'])
        # Codex still reaches the project copy through its pointer.
        self.assertEqual(out['runs']['codex-cli']['description'], AUTH)

    def test_instruction_files_must_lead_to_agents_md(self):
        self.put('CLAUDE.md', '請去讀 AGENTS.md\n')
        with self.assertRaisesRegex(AdapterError, '@AGENTS.md'):
            self.compare(['claude-code'])
        self.put('CLAUDE.md', '@AGENTS.md\n')
        self.put('AGENTS.md', '# changed\n')
        self.assertEqual(self.compare(['claude-code', 'codex-cli'])['runs']['codex-cli']['instructions'], '# changed\n')

    def test_matrix_failed_cell_is_reported_not_run(self):
        data = matrix(('codex', 'reads-agents-md'))
        shutil.rmtree(self.project / '.agents')
        out = self.compare(['claude-code', 'codex-cli'], data)
        self.assertEqual((list(out['runs']), list(out['unsupported'])), (['claude-code'], ['codex-cli']))
