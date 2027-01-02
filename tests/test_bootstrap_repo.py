"""End-to-end checks of the built bootstrap.py (decision v3 Q49).

Runs the committed file as a subprocess in temporary folders: an empty folder,
a folder that already has AGENTS.md, .gitignore and .claude/settings.json, an
update over project-owned edits, a CRLF checkout, and the two hooks inside the
deployed repo. Needs tools/ and the repo root, so mutation runs leave it out.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / 'bootstrap.py'
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'src'))

from project_bootstrap import installer  # noqa: E402
from verification.common import find_bash  # noqa: E402

ANSWERS = {'PROJECT_NAME': '端到端測試', 'ONELINER': '', 'GH_OWNER': 'example-owner',
           'GH_REPO': 'example-repo', 'GH_VISIBILITY': 'private', 'LANG': '繁體中文',
           'TZ': 'Asia/Taipei', 'SECRETS': '.env', 'RUNTIME_DIRS': 'data/', 'STACK_DIRS': '',
           'VERIFY_TARGETS': '', 'FORBIDDEN_OPS': ''}
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid',
               GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.invalid',
               BOOTSTRAP_VERSION_CHECK='off')

# 兩個工具各自讀的 hook 接線檔（期 2：同一組 hook 測試照兩份接線各跑一次）。
WIRINGS = {'claude': '.claude/settings.json', 'codex': '.codex/hooks.json'}
TOOLS = tuple(WIRINGS)

# v3 最後一個發布版（2026-11-21.3）的 bootstrap.py 所在 commit，F18b 拿它當「舊版專案」。
OLD_RELEASE = 'd7303e5'
# hook 與 skill 搬到 .bootstrap/（Q117）之前最後一個發布版。
MOVE_RELEASE = 'v2026-12-18'


def owners():
    return json.loads((ROOT / 'src/kit/owners.json').read_text(encoding='utf-8'))['files']


@unittest.skipIf(sys.version_info < installer.MIN_PY, 'bootstrap.py needs Python 3.12+')
class BootstrapRepoTests(unittest.TestCase):
    def test_mode_zero_download(self):
        import hashlib
        from unittest.mock import MagicMock, patch

        mode = ROOT / 'src/kit/files/.bootstrap/handoff/mode-0.md.tmpl'
        code = mode.read_text(encoding='utf-8').split('### 0-2 ')[1].split('```python')[1].split('```')[0]
        data = b'fixture'
        release = dict(version='2026-12-18.4', tag='v2026-12-18.4', result='通過',
                       bootstrap_sha256=hashlib.sha256(data).hexdigest())
        base = 'https://raw.githubusercontent.com/Baliyoho/project-bootstrap/'
        manifest = base + 'main/docs/releases.json'
        script = base + release['tag'] + '/bootstrap.py'

        def response(url, body):
            handle = MagicMock()
            stream = handle.__enter__.return_value
            stream.geturl.return_value = url
            stream.read.return_value = body
            return handle

        def records(**changes):
            return response(manifest, json.dumps([{}, release | changes]).encode())

        with patch('urllib.request.urlopen') as get, patch('subprocess.call') as run, patch('builtins.print'):
            for replies, error in [
                ([OSError()], OSError),
                ([records(), OSError()], OSError),
                ([records(tag='v2026-12-18')], ValueError),
                ([records(result='未驗證')], ValueError),
                ([records(), response(script, b'corrupt')], ValueError),
                ([records(), response(base + 'other', data)], ValueError),
            ]:
                get.side_effect = replies
                with self.assertRaises(error):
                    exec(code, {})
                run.assert_not_called()

            def install(args):
                self.assertEqual(Path(args[4]).read_bytes(), data)
                self.assertEqual(args[5:], ['--target', 'a b'])
                return 7

            get.reset_mock()
            get.side_effect = [records(), response(script, data)]
            run.side_effect = install
            with patch.object(sys, 'argv', ['install.py', '--target', 'a b']), self.assertRaises(SystemExit) as exit_info:
                exec(code, {})
            self.assertEqual(exit_info.exception.code, 7)
            self.assertEqual([call.args[0] for call in get.call_args_list], [manifest, script])
            self.assertFalse(Path(run.call_args.args[0][4]).exists())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.answers = self.base / 'answers.json'
        self.answers.write_text(json.dumps(ANSWERS, ensure_ascii=False), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def bootstrap(self, *args, cwd=None):
        return subprocess.run([sys.executable, '-X', 'utf8', str(BOOTSTRAP), *args], cwd=cwd,
                              capture_output=True, text=True, encoding='utf-8', env=GIT_ENV)

    def install(self, name, *extra):
        target = self.base / name
        target.mkdir(exist_ok=True)
        done = self.bootstrap('--target', str(target), '--answers', str(self.answers),
                              '--non-interactive', *extra)
        return target, done

    def git(self, cwd, *args, check=True):
        done = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, env=GIT_ENV)
        if check and done.returncode:
            raise AssertionError('git %s: %s' % (' '.join(args), done.stderr))
        return done

    def test_bootstrap_py_is_the_current_build(self):
        import build_kit
        prose, files = build_kit.load_source()
        self.assertEqual(BOOTSTRAP.read_text(encoding='utf-8'), build_kit.load_bootstrap(files),
                         'run python3 -X utf8 tools/build_kit.py')

    def test_python_floor_matches_pyproject(self):
        text = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        floor = re.search(r'requires-python\s*=\s*">=(\d+)\.(\d+)"', text).groups()
        self.assertEqual(tuple(int(n) for n in floor), installer.MIN_PY)

    def test_resume_initial_setup(self):
        for conflict in (False, True):
            target = self.base / str(conflict)
            target.mkdir()
            if conflict:
                (target / 'HANDOFF.md').write_text('original', encoding='utf-8')
            target, done = self.install(target.name)
            self.assertEqual(done.returncode, 0, done.stdout)
            name = 'HANDOFF.md.bootstrap-new' if conflict else 'HANDOFF.md'
            self.assertIn('從 0-4 處理 ' + name + ' 的第一批工作', done.stdout.splitlines()[-1])
            tasks = (target / name).read_text(encoding='utf-8')
            self.assertIn('專用規則 1、2', tasks)
            self.assertIn('docs/rationale.md', tasks)
            if conflict:
                self.assertEqual((target / 'HANDOFF.md').read_text(encoding='utf-8'), 'original')
            skill = target / '.bootstrap/handoff'
            entry = (skill / 'SKILL.md').read_text(encoding='utf-8')
            self.assertLess(entry.index('繼續首次建制'), entry.index('有 `AGENTS.md` ＋ `HANDOFF.md`'))
            self.assertIn('既有專案缺遠端仍照模式 A 停下', entry)
            self.assertIn('HANDOFF.md.bootstrap-new', (skill / 'mode-0.md').read_text(encoding='utf-8'))

    def test_antigravity_app_handoff_checks_current_mode(self):
        """F56 (Q127): the deployed handoff entry points to the sandbox-block handling without pre-asking."""
        target, done = self.install('turbo')
        self.assertEqual(done.returncode, 0, done.stdout)
        skill = target / '.bootstrap/handoff'
        entry = (skill / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('(env.md#桌面-app-的權限模式與沙箱阻擋)', entry)
        self.assertIn('不預先詢問', entry)
        env = (skill / 'env.md').read_text(encoding='utf-8')
        check = env.split('### 桌面 App 的權限模式與沙箱阻擋', 1)[1].split('### ', 1)[0]
        for phrase in ('不預先詢問', 'Operation not permitted', 'Local Permissions', 'Turbo', '請使用者',
                       '不自行開啟', 'ANTIGRAVITY_LS_ADDRESS', 'ANTIGRAVITY_CONVERSATION_ID', 'conversations'):
            self.assertIn(phrase, check)
        self.assertIn('ConversationService/UpdateConversation', env)
        mode_a = (skill / 'mode-a.md').read_text(encoding='utf-8')
        for tool_name in ('Antigravity App', 'Antigravity CLI'):
            self.assertIn(tool_name, mode_a)
        mode_b = (skill / 'mode-b.md').read_text(encoding='utf-8')
        self.assertIn('切回原持有開工標記的分支', mode_b)

    def test_managed_files_and_index(self):
        target, done = self.install('managed')
        self.assertEqual(done.returncode, 0, done.stdout)
        for rel in [*owners(), installer.ANSWERS_FILE]:
            self.git(target, 'add', '--', rel)

        def check(code, needle=''):
            r = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'],
                               cwd=target, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, code, r.stdout + r.stderr)
            self.assertIn(needle, r.stdout)

        def put(rel, text):
            (target / rel).write_text(text, encoding='utf-8')
            self.git(target, 'add', '--', rel)

        check(0)
        self.git(target, 'update-index', '--force-remove', '--', 'docs/history.md')
        check(2, 'docs/history.md')
        self.git(target, 'add', '--', 'docs/history.md')
        check(0)
        for rel, modify, needle in (
                ('AGENTS.md', lambda s: s.replace('推不上去就不算', '改動'), '共用制度'),
                ('.codex/rules/handoff.rules', lambda s: '', '與部署範本不同'),
                ('README.md', lambda s: s + '\n見 v3 Q49。\n', '引用未部署'),
                ('README.md', lambda s: s + '\n見部署包第 5 節。\n', '引用未部署'),
                ('README.md', lambda s: s + '\n見範本說明第 3.11 節。\n', '引用未部署'),
                ('docs/roadmap.md', lambda s: s + s.splitlines()[-1] + '\n', 'ID 重複'),
                ('docs/roadmap.md', lambda s: s.replace(' | 相依 |', ' |'), '欄位「相依」')):
            original = (target / rel).read_text(encoding='utf-8')
            put(rel, modify(original))
            check(2, needle)
            put(rel, original)
        for rel in ('HANDOFF.md', 'docs/roadmap.md'):
            original = (target / rel).read_text(encoding='utf-8')
            put(rel, original + '\n專案待決 Q3；官方 Q4 量化；見 3.2 節。\n')
            check(0)
            put(rel, original)
        for rel in ('AGENTS.md', 'README.md', 'tools/verify_state.py'):
            put(rel, (target / rel).read_text(encoding='utf-8') + '\n# Project\n')
        rel = '.claude/settings.json'
        data = json.loads((target / rel).read_text(encoding='utf-8'))
        data['permissions']['deny'].append('Bash(project-only)')
        data['permissions']['allow'] = []
        put(rel, json.dumps(data))
        check(0)
        original = json.dumps(data)
        data['permissions']['deny'].pop(0)
        put(rel, json.dumps(data))
        check(2, 'permissions.deny')
        put(rel, original)
        rel = '.codex/hooks.json'
        data = json.loads((target / rel).read_text(encoding='utf-8'))
        data['hooks'].pop('SessionStart')
        put(rel, json.dumps(data))
        check(2, 'hooks.SessionStart')

    def test_empty_folder_matches_owners_and_target_shape(self):
        target, done = self.install('empty')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        written = {p.relative_to(target).as_posix() for p in target.rglob('*')
                   if p.is_file() and '.git' not in p.relative_to(target).parts}
        self.assertEqual(written, set(owners()) | {installer.ANSWERS_FILE})
        self.assertIn('@AGENTS.md', (target / 'CLAUDE.md').read_text(encoding='utf-8').split('\n'))
        agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
        start, end = agents.index('<!-- 共用制度開始'), agents.index('<!-- 共用制度結束 -->')
        self.assertLessEqual(agents[start:end].count('\n'), 40)
        self.assertLessEqual(agents.count('\n'), 100)
        self.assertLessEqual((target / 'HANDOFF.md').read_text(encoding='utf-8').count('\n'), 80)
        self.assertTrue((target / '.git').is_dir())
        self.assertEqual(self.git(target, 'status', '--porcelain', '--', '.git').stdout, '')
        self.assertEqual(self.git(target, 'symbolic-ref', 'HEAD').stdout.strip(), 'refs/heads/main')
        self.assertEqual(self.git(target, 'rev-list', '--all').stdout, '', 'the installer must not commit')
        self.assertIn('全部相符', done.stdout)

    def test_existing_files_go_to_sidecars(self):
        target = self.base / 'busy'
        mine = {'AGENTS.md': '# mine\n', '.gitignore': 'node_modules/\n',
                '.claude/settings.json': '{"permissions": {"allow": []}}\n'}
        for rel, text in mine.items():
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            (target / rel).write_text(text, encoding='utf-8')
        target, done = self.install('busy')
        self.assertEqual(done.returncode, 0, done.stdout)
        for rel, text in mine.items():
            self.assertEqual((target / rel).read_text(encoding='utf-8'), text)
            self.assertTrue((target / (rel + '.bootstrap-new')).is_file())
        written = {p.relative_to(target).as_posix() for p in target.rglob('*')
                   if p.is_file() and '.git' not in p.relative_to(target).parts}
        self.assertEqual(written, set(owners()) | {installer.ANSWERS_FILE}
                         | {rel + '.bootstrap-new' for rel in mine})

    def test_git_init_is_skipped_inside_an_existing_work_tree(self):
        outer = self.base / 'outer'
        outer.mkdir()
        self.git(outer, 'init', '-q')
        target, done = self.install('outer/inner')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertFalse((target / '.git').exists())
        self.assertIn('已經在 Git 工作樹裡', done.stdout)

    def test_update_preserves_foreign_antigravity_wiring(self):
        target, done = self.install('agy-update')
        self.assertEqual(done.returncode, 0, done.stdout)
        wiring = target / '.agents/hooks.json'
        wrapper = target / '.bootstrap/hooks/ag-wrap.sh'
        expected = wiring.read_bytes()
        wrapper.unlink()
        wiring.unlink()
        args = ('update', '--target', str(target), '--write')
        done = self.bootstrap(*args)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(wiring.read_bytes(), expected)
        self.assertTrue(wrapper.is_file())
        wiring.write_bytes(b'{"custom": {}}')
        done = self.bootstrap(*args)
        self.assertIn('REVIEW', done.stdout)
        self.assertEqual(wiring.read_bytes(), b'{"custom": {}}')
        sidecar = target / '.agents/hooks.json.bootstrap-new'
        self.assertEqual(sidecar.read_bytes(), expected)
        sidecar.write_bytes(b'pending')
        self.assertNotEqual(self.bootstrap(*args).returncode, 0)
        self.assertEqual(sidecar.read_bytes(), b'pending')

    def test_every_released_antigravity_wiring_is_replaceable(self):
        """沒登記的發布版會被當成專案自己改過，只另存 .bootstrap-new，新的 hook 裝不上（2027-01-02 同步前查出）。"""
        import hashlib
        import sync_project
        rel = '.agents/hooks.json'
        now = (ROOT / 'src/kit/files' / (rel + '.tmpl')).read_text(encoding='utf-8')
        checked = 0
        for tag in self.git(ROOT, 'tag', '-l', 'v*').stdout.split():
            old = self.git(ROOT, 'show', '%s:src/kit/files/%s.tmpl' % (tag, rel), check=False)
            if old.returncode or old.stdout == now:
                continue
            checked += 1
            self.assertIn(hashlib.sha256(old.stdout.encode('utf-8')).hexdigest(), sync_project.REPLACEABLE[rel], tag)
        if not checked:
            self.skipTest('沒有發布標籤（淺層 clone？）')

    def test_update_restores_core_and_keeps_project_content(self):
        target, done = self.install('update')
        self.assertEqual(done.returncode, 0, done.stdout)
        edits = {
            'AGENTS.md': lambda t: t + '\n## 專案自己的段落\n\n- 不准動\n',
            'README.md': lambda t: t + '\n專案自己寫的 README\n',
            'HANDOFF.md': lambda t: t.replace('## 地雷與注意事項', '## 地雷與注意事項\n\n- 專案自己的地雷'),
            '.gitignore': lambda t: t + 'project-only/\n',
            'tools/verify_state.py': lambda t: t + '\n# project checks\n',
        }
        for rel, edit in edits.items():
            path = target / rel
            path.write_text(edit(path.read_text(encoding='utf-8')), encoding='utf-8')
        settings = json.loads((target / '.claude/settings.json').read_text(encoding='utf-8'))
        settings['permissions'] = {'allow': ['Bash(ls)']}
        (target / '.claude/settings.json').write_text(json.dumps(settings), encoding='utf-8')
        mode_a = target / '.bootstrap/handoff/mode-a.md'
        pristine = mode_a.read_bytes()
        mode_a.write_text('drifted\n', encoding='utf-8')
        before = {rel: (target / rel).read_text(encoding='utf-8') for rel in edits}

        preview = self.bootstrap('update', '--target', str(target))
        self.assertEqual(preview.returncode, 0, preview.stdout)
        self.assertEqual(mode_a.read_text(encoding='utf-8'), 'drifted\n')
        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(mode_a.read_bytes(), pristine)
        for rel, text in before.items():
            self.assertEqual((target / rel).read_text(encoding='utf-8'), text, rel)
        merged = json.loads((target / '.claude/settings.json').read_text(encoding='utf-8'))
        self.assertEqual(merged['permissions']['allow'], ['Bash(ls)'])   # 專案自己加的保留
        template = json.loads((ROOT / 'src/kit/files/.claude/settings.json.tmpl').read_text(encoding='utf-8'))
        self.assertEqual(merged['permissions']['deny'], template['permissions']['deny'])   # 範本的禁止規則補上

    def test_update_lists_files_it_did_not_restore(self):
        """2026-12-14：hook 不見時，update 只說雜湊全部相符，看不出有檔沒更新也沒比對。"""
        target, done = self.install('absent')
        self.assertEqual(done.returncode, 0, done.stdout)
        for args in ((), ('--write',)):
            self.assertNotIn('缺檔', self.bootstrap('update', '--target', str(target), *args).stdout)
        gone = ('.bootstrap/hooks/pre-push-handoff.sh', 'docs/glossary.md')
        for rel in gone:
            (target / rel).unlink()
        (target / '.bootstrap/handoff/mode-a.md').unlink()      # update 會補的不算缺
        os.replace(target / 'ARCHITECTURE.md', target / 'ARCHITECT.md')   # 會搬回來的也不算缺
        for args in ((), ('--write',)):
            done = self.bootstrap('update', '--target', str(target), *args)
            self.assertEqual(done.returncode, 0, done.stdout)
            self.assertIn('沒更新也沒比對：%s\n' % '、'.join(gone), done.stdout)
        self.assertIn('寫入的 1 個逐檔讀回比對，雜湊全部相符', done.stdout)
        self.assertFalse((target / gone[0]).exists())

    def test_update_reports_check_separately(self):
        target, made = self.install('check-update')
        self.assertEqual(made.returncode, 0, made.stdout)
        for rel in sorted(owners()) + [installer.ANSWERS_FILE]:
            self.git(target, 'add', '--', rel)

        def update(expected):
            done = self.bootstrap('update', '--target', str(target), '--write')
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn('更新：通過', done.stdout)
            self.assertIn('制度檢查：' + expected, done.stdout)
            return done.stdout

        update('通過')
        path = target / 'README.md'
        with path.open('a', encoding='utf-8') as f:
            f.write('\n[連結](missing.md)\n')
        preview = self.bootstrap('update', '--target', str(target))
        self.assertNotIn('制度檢查：', preview.stdout)
        self.assertIn('missing.md', update('未達成'))
        (target / 'tools/check_system.py').unlink()
        update('未驗證')
        self.assertFalse((target / 'tools/check_system.py').exists())

    def test_update_ambiguous_heading_keeps_text(self):
        target, made = self.install('ambiguous')
        self.assertEqual(made.returncode, 0, made.stdout)
        h = target / 'HANDOFF.md'
        text = h.read_text(encoding='utf-8').replace('## repo 外成果\n\n- 無。', '原文可能屬於任何一節')
        text = text.replace('## 目前進度', '## 自訂進度') + '\n```\n## 已完成\n```\n'
        h.write_text(text, encoding='utf-8')
        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('缺「## repo 外成果」', done.stdout)
        self.assertIn('缺「## 目前進度」', done.stdout)
        self.assertEqual(h.read_text(encoding='utf-8'), text)

    def test_missing_document_structure_is_repaired_or_listed(self):
        import runpy
        import sync_project
        target, made = self.install('structure')
        self.assertEqual(made.returncode, 0, made.stdout)
        gen = self.base / 'authority'
        shutil.copytree(target, gen, ignore=shutil.ignore_patterns('.git'))
        checker = runpy.run_path(str(gen / 'tools/check_system.py'))
        required = dict(checker['REQUIRED_HEADINGS'])
        required['HANDOFF.md'] = (['## ' + h for h in checker['HANDOFF_SECTIONS']]
                                  + ['- **%s**' % f for f in checker['HANDOFF_FIELDS']])
        for rel, labels in required.items():
            path = target / rel
            original = path.read_text(encoding='utf-8')
            for label in labels:
                key = label.split('|')[0]
                with self.subTest(rel=rel, key=key):
                    lines = original.splitlines(keepends=True)
                    at = next(i for i, l in enumerate(lines) if l.startswith(key))
                    del lines[at]
                    partial = ''.join(lines)
                    path.write_text(partial, encoding='utf-8')
                    plan = sync_project.sync(target, gen)
                    self.assertFalse(plan.errors, plan.errors)
                    new = next((t for _, t, r in plan.writes if r == rel), partial)
                    if key not in new:
                        self.assertIn('缺「%s」' % key.removeprefix('- **').removesuffix('**'),
                                      '\n'.join(plan.msgs))
                        self.assertEqual(partial, new)
                    else:
                        self.assertEqual(new.split(), original.split())
                    path.write_text(original, encoding='utf-8')

    def test_update_over_a_crlf_checkout(self):
        """A Windows checkout with core.autocrlf: same text, CRLF bytes. Update must not churn it."""
        target, done = self.install('crlf')
        self.assertEqual(done.returncode, 0, done.stdout)
        agents = target / 'AGENTS.md'
        agents.write_text(agents.read_text(encoding='utf-8') + '\n- 專案的 CRLF 規則\n', encoding='utf-8')
        for path in target.rglob('*'):
            if path.is_file() and '.git' not in path.relative_to(target).parts:
                path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        skill = target / '.claude/skills/handoff/SKILL.md'
        crlf = skill.read_bytes()
        preview = self.bootstrap('update', '--target', str(target))
        self.assertIn('預演：0 個檔要改', preview.stdout)
        mode_a = target / '.bootstrap/handoff/mode-a.md'
        mode_a.write_bytes(b'drifted\r\n')
        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('全部相符', done.stdout)
        self.assertTrue(skill.read_bytes() == crlf, 'an unchanged CRLF file was rewritten')
        self.assertFalse(b'\r\n' in mode_a.read_bytes(), 'a rewritten core file is not LF')
        self.assertIn('專案的 CRLF 規則', agents.read_text(encoding='utf-8'))

    def test_update_refuses_a_secret_in_the_answers_file(self):
        target, done = self.install('secret')
        path = target / installer.ANSWERS_FILE
        data = json.loads(path.read_text(encoding='utf-8'))
        data['answers']['ONELINER'] = 'AKIA' + 'A' * 16
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.bootstrap('update', '--target', str(target), '--write').returncode, 2)

    def test_hooks_run_in_the_deployed_repo(self):
        bash = find_bash()
        if not bash and os.name != 'nt':
            self.skipTest('needs bash for the hooks')
        self.assertIsNotNone(bash, '找不到可讀取專案路徑的 Git Bash')
        target, done = self.install('hooks')
        self.assertEqual(done.returncode, 0, done.stdout)
        for rel in sorted(owners()) + [installer.ANSWERS_FILE]:
            self.git(target, 'add', '--', rel)
        self.git(target, 'commit', '-qm', 'bootstrap')
        remote = self.base / 'origin.git'
        # -b main：不靠這台機器的 init.defaultBranch（2026-12-11 Windows 沒設，裸庫 HEAD 指向 master，clone 出空的工作樹）
        self.git(self.base, 'init', '-q', '--bare', '-b', 'main', str(remote))
        self.git(target, 'remote', 'add', 'origin', str(remote))
        self.git(target, 'push', '-qu', 'origin', 'main')
        facts = subprocess.run([bash, '.bootstrap/hooks/git-freshness.sh'], cwd=target, capture_output=True,
                               text=True, encoding='utf-8', env=GIT_ENV)
        self.assertEqual(facts.returncode, 0, facts.stderr)
        context = json.loads(facts.stdout)['hookSpecificOutput']['additionalContext']
        self.assertIn('落後 origin/main 0 個 commit、領先 0 個', context)
        self.assertIn('無（已交棒）', context)

        def pre_push(command):
            payload = json.dumps({'tool_name': 'Bash', 'tool_input': {'command': command}})
            return subprocess.run([bash, '.bootstrap/hooks/pre-push-handoff.sh'], cwd=target, input=payload,
                                  capture_output=True, text=True, encoding='utf-8', env=GIT_ENV)
        self.assertEqual(pre_push('git status').returncode, 0)
        (target / 'README.md').write_text('changed\n', encoding='utf-8')
        self.git(target, 'commit', '-qam', 'work without a marker')
        self.assertEqual(pre_push('git push').returncode, 2)

    # ── 期 1：F17、F18b 照需求的「怎麼驗」──────────────────────────────────

    def test_empty_folder_install_passes_the_deployed_check(self):
        """F17：空資料夾跑安裝，部署出去的制度檢查通過。"""
        target, done = self.install('checked')
        self.assertEqual(done.returncode, 0, done.stdout)
        for rel in sorted(owners()) + [installer.ANSWERS_FILE]:
            self.git(target, 'add', '--', rel)
        check = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=target,
                               capture_output=True, text=True, encoding='utf-8', env=GIT_ENV)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn('[entry]', check.stdout)

    def test_every_answer_is_reachable_from_the_entries(self):
        """F53：使用者從 README、接棒者從 AGENTS 循連結，找得到目的、規則、決策、進度、交接與歷史。"""
        target, done = self.install('reach')
        self.assertEqual(done.returncode, 0, done.stdout)
        answers = {'README.md': '## 為什麼做', 'AGENTS.md': '### 共用規則', 'docs/history.md': '## 決定紀錄',
                   'docs/roadmap.md': '## 項目', 'HANDOFF.md': '## 未完成／下一步', 'docs/rationale.md': '### 共用規則 1'}

        def reach(entry):
            seen, queue = set(), [entry]
            while queue:
                rel = queue.pop()
                path = target / rel
                if rel in seen or not path.is_file() or path.suffix != '.md':
                    continue
                seen.add(rel)
                for link in re.findall(r'\]\(([^)#\s]+)', path.read_text(encoding='utf-8')):
                    if '://' not in link:
                        found = (path.parent / link).resolve()
                        if found.is_relative_to(target.resolve()):
                            queue.append(found.relative_to(target.resolve()).as_posix())
            return seen
        for entry in ('README.md', 'AGENTS.md'):
            self.assertLessEqual(set(answers), reach(entry), entry)
        for rel, head in answers.items():
            self.assertIn(head, (target / rel).read_text(encoding='utf-8'), rel)
        (target / 'README.md').write_text('# 沒有連結\n', encoding='utf-8')
        self.assertFalse(set(answers) <= reach('README.md'), '反例：入口斷了就到不了')

    @staticmethod
    def lock_dir(path, locked):
        """讓資料夾裡不能新增檔案或子資料夾（安裝程式先在同資料夾開暫存檔再 os.replace，這樣就寫不進去）。

        POSIX 用 0o555；Windows 的資料夾唯讀屬性擋不住建檔，改用 icacls 對 Everyone 加「拒絕新增檔案、
        新增子資料夾」（WD,AD），效果跟 0o555 相同，原地覆寫既有檔一樣不擋（2026-12-11 Windows 11 實測）。
        """
        if os.name == 'nt':
            args = ['/deny', '*S-1-1-0:(WD,AD)'] if locked else ['/remove:d', '*S-1-1-0']
            subprocess.run(['icacls', str(path), *args], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            path.chmod(0o555 if locked else 0o755)

    @unittest.skipIf(os.name == 'nt' and not shutil.which('icacls'), 'Windows 上沒有 icacls')
    @unittest.skipIf(os.name not in ('posix', 'nt') or (hasattr(os, 'geteuid') and os.geteuid() == 0),
                     'needs POSIX permissions and a non-root user, or Windows ACLs')
    def test_install_and_update_report_write_failures(self):
        """F17、F18b：寫不進去時向操作者報錯（exit 2、說哪個檔、已寫了哪些），不丟 traceback。"""
        locked = self.base / 'locked'
        locked.mkdir()
        self.lock_dir(locked, True)
        try:
            target, done = self.install('locked')
        finally:
            self.lock_dir(locked, False)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn('寫入失敗', done.stdout)
        self.assertIn('已寫入 無', done.stdout)
        self.assertNotIn('Traceback', done.stderr)

        target, done = self.install('update-locked')
        self.assertEqual(done.returncode, 0, done.stdout)
        skill = target / '.bootstrap/handoff'
        (skill / 'mode-a.md').write_text('drifted\n', encoding='utf-8')
        self.lock_dir(skill, True)
        try:
            failed = self.bootstrap('update', '--target', str(target), '--write')
        finally:
            self.lock_dir(skill, False)
        self.assertEqual(failed.returncode, 2, failed.stdout + failed.stderr)
        self.assertIn('寫入失敗', failed.stdout)
        self.assertNotIn('Traceback', failed.stderr)
        self.assertEqual((skill / 'mode-a.md').read_text(encoding='utf-8'), 'drifted\n')

    def test_update_preview_points_out_shared_edits_and_allows_fills(self):
        """F36：同一份 AGENTS.md 分別改專案區與共用區，加上合法填寫 check_system.py 的「專案設定」，
        預演只指出共用區被改。"""
        target, done = self.install('owners')
        self.assertEqual(done.returncode, 0, done.stdout)
        agents = target / 'AGENTS.md'
        agents.write_text(agents.read_text(encoding='utf-8') + '\n### 專案自己的規則\n\n- 專案區的改動\n',
                          encoding='utf-8')
        checker = target / 'tools/check_system.py'
        text = checker.read_text(encoding='utf-8')
        filled = text.replace('STALE_PATTERNS = [\n', "STALE_PATTERNS = [\n    ('old.example', '舊網址'),\n", 1)
        self.assertNotEqual(filled, text)
        checker.write_text(filled, encoding='utf-8')
        preview = self.bootstrap('update', '--target', str(target))
        self.assertEqual(preview.returncode, 0, preview.stdout)
        self.assertIn('預演：0 個檔要改', preview.stdout)
        self.assertNotIn('UPDATE', preview.stdout)

        shared = agents.read_text(encoding='utf-8')
        self.assertIn('### 協作目標', shared)
        agents.write_text(shared.replace('### 協作目標', '### 偷改的目標', 1), encoding='utf-8')
        preview = self.bootstrap('update', '--target', str(target))
        self.assertEqual(preview.returncode, 0, preview.stdout)
        self.assertIn('預演：1 個檔要改', preview.stdout)
        self.assertRegex(preview.stdout, r'UPDATE AGENTS\.md（換成權威版「共用制度」')
        self.assertNotIn('UPDATE tools/check_system.py', preview.stdout)

    def test_update_names_shared_files_edited_in_place(self):
        """2026-12-22：update 換掉就地改過的共用檔以前沒有任何提示。只提示、不擋；專案自己的部分不算。"""
        target, done = self.install('edited')
        self.assertEqual(done.returncode, 0, done.stdout)
        answers = target / installer.ANSWERS_FILE
        written = json.loads(answers.read_text(encoding='utf-8'))['written']
        edits = {'.bootstrap/handoff/mode-a.md': lambda t: t + '\n就地加的\n',
                 'tools/check_system.py': lambda t: t + '\n# 就地加的\n',
                 'AGENTS.md': lambda t: t.replace('### 協作目標', '### 偷改的目標', 1) + '\n- 專案自己的\n'}
        self.assertLessEqual(set(edits), set(written))
        self.assertNotIn('HANDOFF.md', written)
        for rel, edit in edits.items():
            path = target / rel
            path.write_text(edit(path.read_text(encoding='utf-8')), encoding='utf-8')
        with (target / 'README.md').open('a', encoding='utf-8') as f:
            f.write('\n專案自己的段落\n')
        for args in ((), ('--write',)):
            done = self.bootstrap('update', '--target', str(target), *args)
            self.assertEqual(done.returncode, 0, done.stdout)
            line = next(l for l in done.stdout.splitlines() if l.startswith('注意'))
            self.assertIn('3 個檔的共用部分跟上次安裝或更新寫入的不同', line)
            self.assertEqual(set(line.rsplit('：', 1)[1].split('、')), set(edits))
        self.assertNotIn('注意', self.bootstrap('update', '--target', str(target)).stdout)
        self.assertEqual(json.loads(answers.read_text(encoding='utf-8'))['written'], written)

        # 舊版裝的專案沒有紀錄：說看不出來，不說沒改過；更新過一次就有紀錄。
        data = json.loads(answers.read_text(encoding='utf-8'))
        del data['written']
        answers.write_text(json.dumps(data), encoding='utf-8')
        (target / '.bootstrap/handoff/mode-a.md').write_text('舊版內容\n', encoding='utf-8')
        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertIn('1 個檔的共用部分沒有上次寫入的紀錄，看不出有沒有就地改過，會換成新版：.bootstrap/handoff/mode-a.md',
                      done.stdout)
        self.assertEqual(json.loads(answers.read_text(encoding='utf-8'))['written'], written)

    def test_pending_lists_everything_not_applied(self):
        """2026-12-22：有搬檔時，「還沒套用」拿搬檔的個數去切寫檔清單，少列檔；待刪的也沒列。"""
        import sync_project
        base = self.base / 'pending'
        base.mkdir()
        (base / 'old').write_text('m', encoding='utf-8')
        (base / 'gone').write_text('g', encoding='utf-8')
        (base / 'blocked').write_text('不是資料夾', encoding='utf-8')
        plan = sync_project.Plan()
        plan.move(base / 'old', base / 'new', 'old')
        plan.update(base / 'blocked/a', 'blocked/a', 'a')
        plan.update(base / 'b', 'b', 'b')
        plan.remove(base / 'gone', 'gone', 'elsewhere')
        done, error = sync_project.apply_plan(plan)
        self.assertEqual((done, error[0]), (['old → new'], 'blocked/a'))
        self.assertEqual(plan.pending(done), ['blocked/a', 'b', 'gone（刪除）'])

    def test_update_moves_shared_files_to_bootstrap_folder(self):
        """Q117、Q138：用 v2026-12-18（hook 與 skill 還在 .claude/）裝，再用現在的 bootstrap.py 升級。

        搬到 .bootstrap/ 之後，舊位置沒改過的檔刪掉、改過的留著並列 MIGRATE；專案自己的 hook 不動；
        三份接線換成新路徑、同一支腳本不掛兩次；.agents/hooks.json 是發布過的舊版就直接換，不另存待合併檔。"""
        old = self.git(ROOT, 'show', MOVE_RELEASE + ':bootstrap.py', check=False)
        if old.returncode:
            self.skipTest('沒有 %s 的 bootstrap.py（淺層 clone？）' % MOVE_RELEASE)
        old_bootstrap = self.base / 'move-bootstrap.py'
        old_bootstrap.write_text(old.stdout, encoding='utf-8')
        target = self.base / 'move'
        target.mkdir()
        done = subprocess.run([sys.executable, '-X', 'utf8', str(old_bootstrap), '--target', str(target),
                               '--answers', str(self.answers), '--non-interactive'],
                              capture_output=True, text=True, encoding='utf-8', env=GIT_ENV)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((target / '.claude/hooks/git-freshness.sh').is_file())
        edited = target / '.claude/hooks/pre-push-handoff.sh'
        edited.write_text(edited.read_text(encoding='utf-8') + '# 專案就地改的\n', encoding='utf-8')
        own = target / '.claude/hooks/project-own.sh'
        own.write_text('#!/usr/bin/env bash\n', encoding='utf-8')

        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('MIGRATE .claude/hooks/pre-push-handoff.sh', done.stdout)
        fresh, made = self.install('move-fresh')
        self.assertEqual(made.returncode, 0, made.stdout)
        for rel, spec in owners().items():
            if spec.get('owner') in ('core', 'adapter') and spec.get('update') in ('whole', 'wiring'):
                self.assertEqual((target / rel).read_bytes(), (fresh / rel).read_bytes(), rel)
        for rel in ('.claude/hooks/git-freshness.sh', '.claude/hooks/ag-wrap.sh', '.claude/hooks/codex-hook.cmd',
                    '.claude/skills/handoff/mode-a.md', '.claude/skills/handoff/env.md',
                    '.claude/skills/self-check/report.tmpl', '.agents/hooks.json.bootstrap-new'):
            self.assertFalse((target / rel).exists(), rel)
        self.assertEqual(edited.read_text(encoding='utf-8').count('專案就地改的'), 1)
        self.assertTrue(own.is_file())
        preview = self.bootstrap('update', '--target', str(target))
        self.assertIn('預演：0 個檔要改', preview.stdout)

    def test_update_upgrades_an_old_release_and_keeps_project_content(self):
        """F18b：用舊版（v3 最後一版）bootstrap.py 裝、加專案內容，再用現在的 bootstrap.py 升級。"""
        old = self.git(ROOT, 'show', OLD_RELEASE + ':bootstrap.py', check=False)
        if old.returncode:
            self.skipTest('沒有舊版的 commit %s（淺層 clone？）' % OLD_RELEASE)
        old_bootstrap = self.base / 'old-bootstrap.py'
        old_bootstrap.write_text(old.stdout, encoding='utf-8')
        target = self.base / 'old'
        target.mkdir()
        done = subprocess.run([sys.executable, '-X', 'utf8', str(old_bootstrap), '--target', str(target),
                               '--answers', str(self.answers), '--non-interactive'],
                              capture_output=True, text=True, encoding='utf-8', env=GIT_ENV)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        project = {
            'AGENTS.md': '\n### 專案自己的規則\n\n- 舊專案寫的，升級後要還在\n',
            'README.md': '\n舊專案自己寫的 README 段落\n',
            '.gitignore': 'old-project-only/\n',
        }
        for rel, extra in project.items():
            path = target / rel
            path.write_text(path.read_text(encoding='utf-8') + extra, encoding='utf-8')
        handoff = target / 'HANDOFF.md'
        handoff.write_text(handoff.read_text(encoding='utf-8').replace(
            '## 地雷與注意事項', '## 地雷與注意事項\n\n- 舊專案自己的地雷'), encoding='utf-8')

        done = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('全部相符', done.stdout)

        # 制度部分符合新版：跟現在的 bootstrap.py 在空資料夾裝出來的逐位元組相同
        fresh, made = self.install('fresh')
        self.assertEqual(made.returncode, 0, made.stdout)
        whole = [rel for rel, spec in owners().items()
                 if spec.get('owner') in ('core', 'adapter') and spec.get('update') == 'whole']
        self.assertTrue(whole)
        for rel in whole:
            self.assertEqual((target / rel).read_bytes(), (fresh / rel).read_bytes(), rel)
        agents = (target / 'AGENTS.md').read_text(encoding='utf-8')
        new_agents = (fresh / 'AGENTS.md').read_text(encoding='utf-8')
        start, end = '<!-- 共用制度開始', '<!-- 共用制度結束 -->'
        self.assertEqual(agents[agents.index(start):agents.index(end)],
                         new_agents[new_agents.index(start):new_agents.index(end)])
        for heading in re.findall(r'^- \*\*(.+?)\*\*：', (fresh / 'HANDOFF.md').read_text(encoding='utf-8'), re.M):
            self.assertIn('**%s**' % heading, handoff.read_text(encoding='utf-8'), '升級後缺 HANDOFF 欄位')
        # 專案內容完整保留
        for rel, extra in project.items():
            self.assertIn(extra.strip(), (target / rel).read_text(encoding='utf-8'), rel)
        self.assertIn('舊專案自己的地雷', handoff.read_text(encoding='utf-8'))

    # ── 期 1 D 段：用 v4 範本部署後，兩支 hook 照需求的「怎麼驗」實跑 ──────────────

    def deployed_with_origin(self, name):
        """部署一份、提交、推到本機 bare origin；回傳 (專案, origin)。"""
        target, done = self.install(name)
        self.assertEqual(done.returncode, 0, done.stdout)
        for rel in sorted(owners()) + [installer.ANSWERS_FILE]:
            self.git(target, 'add', '--', rel)
        self.git(target, 'commit', '-qm', 'bootstrap')
        remote = self.base / (name + '-origin.git')
        # -b main：不靠這台機器的 init.defaultBranch（2026-12-11 Windows 沒設，裸庫 HEAD 指向 master，clone 出空的工作樹）
        self.git(self.base, 'init', '-q', '--bare', '-b', 'main', str(remote))
        self.git(target, 'remote', 'add', 'origin', str(remote))
        self.git(target, 'push', '-qu', 'origin', 'main')
        return target, remote

    def test_antigravity_launcher(self):
        target, _ = self.deployed_with_origin('agy 空白')
        cwd = target / '.agents'
        group = json.loads((cwd / 'hooks.json').read_text(encoding='utf-8'))['project-handoff']

        def invoke(event, **extra):
            handler = group[event][0]
            if event == 'PreToolUse':
                handler = handler['hooks'][0]
            payload = dict(extra, hookEventName=event, cwd=str(target))
            # D1 的程序目錄與引號行為。Windows 以 cmd 驗收，產品觸發另測。
            done = subprocess.run(handler['command'], shell=True, cwd=cwd, env=GIT_ENV,
                                  input=json.dumps(payload), capture_output=True, text=True,
                                  encoding='utf-8', timeout=handler['timeout'])
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stderr, '')
            return json.loads(done.stdout)

        facts = invoke('SessionStart')['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertIn('落後 origin/main 0 個 commit、領先 0 個', facts)
        self.git(target, 'commit', '--allow-empty', '-qm', 'work without handoff')
        call = {'name': 'run_command', 'args': {'CommandLine': 'git push'}}
        denial = invoke('PreToolUse', toolCall=call)
        self.assertEqual(denial['decision'], 'deny')
        self.assertIn('[handoff-check]', denial['reason'])
        for command in ('git status', 'cat .agents/skills/handoff/SKILL.md'):
            call['args']['CommandLine'] = command
            self.assertEqual(invoke('PreToolUse', toolCall=call), {'decision': 'allow'})
        self.assertEqual(invoke('PreToolUse', toolCall={}), {})

        # 接棒：只在一輪的第一次呼叫模型前、主對話、說了接棒時動作
        self.git(target, 'push', '-q')
        talk = {'conversationId': 'c1', 'rootConversationId': 'c1', 'invocationNum': 0, 'lastUserInput': '接棒'}
        for other in ({'lastUserInput': '今天天氣'}, {'invocationNum': 1}, {'rootConversationId': 'c0'}, {'lastUserInput': '接棒要怎麼做？'}):
            self.assertEqual(invoke('PreInvocation', **dict(talk, **other)), {}, other)
        text = invoke('PreInvocation', **talk)['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertIn('hook 已接棒完成', text)
        self.assertIn('[handoff-steps]', text)
        self.git(target, 'fetch', '-q')
        self.git(target, 'grep', '-qE', '工作中.*Antigravity', 'origin/main', '--', 'HANDOFF.md')      # 找不到就結束碼 1
        self.assertEqual(invoke('PreInvocation', **talk), {})

    def test_codex_takeover_wiring(self):
        """照部署出去的接線原樣跑，從子目錄、提示用真的 UTF-8：Windows 要經 PowerShell、cmd 與 Git Bash 三層。"""
        target, _ = self.deployed_with_origin('codex 空白')
        quiet = self.run_wiring('codex', 'UserPromptSubmit', target / 'tools', {'prompt': '今天天氣'})
        self.assertEqual((quiet.returncode, quiet.stdout.strip()), (0, ''), quiet.stderr)
        done = self.run_wiring('codex', 'UserPromptSubmit', target / 'tools', {'prompt': '接棒'})
        self.assertEqual(done.returncode, 0, done.stderr)
        given = json.loads(done.stdout)['hookSpecificOutput']
        self.assertEqual(set(given), {'hookEventName', 'additionalContext'})
        self.assertIn('hook 已接棒完成', given['additionalContext'])
        self.git(target, 'fetch', '-q')
        self.git(target, 'grep', '-qE', '工作中.*Codex', 'origin/main', '--', 'HANDOFF.md')      # 找不到就結束碼 1

    def run_wiring(self, tool, event, cwd, payload, **env):
        """照部署出去的接線檔跑一次 hook：指令字串、殼層與 payload 都照該工具的實際作法。

        Claude Code 讀 .claude/settings.json、Codex 讀 .codex/hooks.json；Windows 上 Codex 用
        commandWindows 經 PowerShell 啟動。cwd 可以是子目錄，接線自己找 repo 根。
        """
        repo = Path(subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=cwd, capture_output=True,
                                   text=True, encoding='utf-8', check=True).stdout.strip())
        groups = json.loads((repo / WIRINGS[tool]).read_text(encoding='utf-8'))['hooks'][event]
        # 跟工具一樣照 matcher 挑：Claude Code 的 PreToolUse 另有一組只接改名工具。
        groups = [g for g in groups if re.fullmatch(g.get('matcher') or '.*', payload.get('tool_name', ''))]
        self.assertEqual(len(groups), 1, '%s 的 %s 不只一組接線' % (WIRINGS[tool], event))
        self.assertEqual(len(groups[0]['hooks']), 1)
        hook = groups[0]['hooks'][0]
        if os.name == 'nt' and tool == 'codex':
            argv = [shutil.which('pwsh') or 'powershell', '-NoProfile', '-Command', hook['commandWindows']]
        elif os.name == 'nt':
            bash = find_bash()  # PATH 上的 bash 可能是 WSL。
            self.assertIsNotNone(bash, '找不到可讀取專案路徑的 Git Bash')
            argv = [bash, '-c', hook['command']]
        else:
            argv = ['/bin/sh', '-c', hook['command']]
        common = {'session_id': 'test-session', 'transcript_path': str(self.base / 'transcript.jsonl'),
                  'cwd': str(cwd), 'hook_event_name': event}
        if tool == 'codex':   # Codex 實測的共同欄位多 model、permission_mode；PreToolUse 多 turn_id、tool_use_id
            common.update(model='test-model', permission_mode='default')
            if event == 'PreToolUse':
                common.update(turn_id='test-turn', tool_use_id='test-call')
        run_env = dict(GIT_ENV, HOME=str(self.base), **env)
        return subprocess.run(argv, cwd=cwd, input=json.dumps(dict(common, **payload), ensure_ascii=False),
                              capture_output=True, text=True, encoding='utf-8', env=run_env)

    def facts(self, cwd, tool='claude', **env):
        done = self.run_wiring(tool, 'SessionStart', cwd, {'source': 'startup'}, **env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # Windows 的 Codex 啟動器會在 JSON 前加一行純文字標頭
        body = done.stdout[done.stdout.index('{'):]
        return json.loads(body)['hookSpecificOutput']['additionalContext']

    def set_busy(self, repo, value):
        handoff = repo / 'HANDOFF.md'
        text = handoff.read_text(encoding='utf-8')
        new = re.sub(r'^- \*\*工作中\*\*：.*$', '- **工作中**：' + value, text, count=1, flags=re.M)
        self.assertNotEqual(new, text, '範本的 HANDOFF.md 沒有「工作中」那一列')
        handoff.write_text(new, encoding='utf-8')

    def facts_each(self, cwd, **env):
        """兩種接線（Claude Code 的 .claude/settings.json、Codex 的 .codex/hooks.json 與它的 payload）在同一個狀態
        各跑一次，開場文字要相同（時間那一行除外），回傳那段文字。2026-12-10 起兩種接線共用同一份假專案，
        不再各建一份做同一組斷言。"""
        texts = {tool: self.facts(cwd, tool, **env) for tool in TOOLS}
        clock = re.compile(r'^\[facts\] 時間 .*$', re.M)
        self.assertEqual(len({clock.sub('', text) for text in texts.values()}), 1, texts)
        return texts['claude']

    def test_session_start_reports_behind_busy_and_lag(self):
        """兩種接線：F9a 落後數、F4 占用者、F25 分支各自的標記、F18a 版本落後。"""
        target, remote = self.deployed_with_origin('facts')
        self.git(target, 'push', '-q', 'origin', 'main:feature')   # B 分支，標記是已交棒
        peer = self.base / 'peer'
        self.git(self.base, 'clone', '-q', str(remote), str(peer))
        self.git(peer, 'fetch', '-q', 'origin', 'feature:feature')

        busy = '`desk` ／ `Claude Code` ／ `㊣　12.08.10｜測試｜工作中｜交棒0次`，2026-12-08 10:00 (+08) 開工'
        self.set_busy(target, busy)
        self.git(target, 'commit', '-qam', 'chore(handoff): desk 開工')
        (target / 'README.md').write_text('第二個 commit\n', encoding='utf-8')
        self.git(target, 'commit', '-qam', 'work')
        self.git(target, 'push', '-q', 'origin', 'main')

        context = self.facts_each(peer / 'docs')   # 從子目錄開場，接線自己找 repo 根
        # F9a：落後的 repo 開場，輸出含落後數
        self.assertIn('本機落後 origin/main 2 個 commit、領先 0 個', context)
        # Q130：落後時本機那份 HANDOFF 是舊的，開場要報出這個事實
        self.assertIn('本機 HANDOFF.md 跟 origin 那份不同', context)
        # F4：標記被占用的 repo 開場，輸出含該值（照原文）
        self.assertIn('origin 上的 HANDOFF：- **工作中**：' + busy, context)

        # F25：A（main）被占用時，B（feature）開場只看 B 自己的標記，不報 A 的占用
        self.git(peer, 'switch', '-q', 'feature')
        context = self.facts_each(peer)
        self.assertIn('origin 上的 HANDOFF：- **工作中**：無（已交棒）', context)
        self.assertNotIn('desk', context)
        self.assertIn('分支 feature', context)
        self.assertNotIn('HANDOFF.md 跟 origin 那份不同', context)

        # F18a：舊版專案開場印出版本落後提示（上游版本放進 12 小時快取，不連網）
        version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
        agents = (peer / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertIn('共用制度開始 source: src/kit v' + version, agents)
        (peer / '.claude/.bootstrap-version').write_text('2999-01-01', encoding='utf-8')
        context = self.facts_each(peer, **{'BOOTSTRAP_VERSION_CHECK': ''})
        self.assertIn('共用制度落後：本機 v%s，上游 v2999-01-01' % version, context)
        self.assertEqual(len(context.splitlines()), 4, context)   # 快取檔被 .gitignore 排除，不算未追蹤
        self.assertIn('未提交或未追蹤 0 個檔', context)
        # 同版不印
        (peer / '.claude/.bootstrap-version').write_text(version, encoding='utf-8')
        self.assertNotIn('共用制度', self.facts_each(peer, **{'BOOTSTRAP_VERSION_CHECK': ''}))

    def test_session_start_reports_changed_premises(self):
        """兩種接線：F28 前提變更合進預設分支後，從另一條分支開場要指出來。"""
        self.check_premises()

    def add_premise(self, repo, line):
        """在 docs/history.md「前提變更」一節最後加一筆（只往後加）；第一筆取代範本的「- 無。」。"""
        history = repo / 'docs/history.md'
        text = history.read_text(encoding='utf-8').replace('## 前提變更\n\n- 無。\n', '## 前提變更\n\n', 1)
        new = re.sub(r'(## 前提變更\n\n(?:- .*\n)*)', lambda m: m.group(1) + line + '\n', text, count=1)
        self.assertNotEqual(new, text, '範本的 docs/history.md 沒有「前提變更」一節')
        history.write_text(new, encoding='utf-8')

    def check_premises(self):
        target, remote = self.deployed_with_origin('premise')
        self.git(target, 'push', '-q', 'origin', 'main:b')        # B 分支從這裡分出
        peer = self.base / 'peer'
        self.git(self.base, 'clone', '-q', str(remote), str(peer))
        self.git(peer, 'switch', '-q', 'b')
        quiet = {'BOOTSTRAP_VERSION_CHECK': 'off'}
        self.assertNotIn('前提', self.facts_each(peer, **quiet))   # 還沒有變更

        # A 改了兩邊都依賴的前提，合進預設分支（這裡直接提交到 main 代表合併後的結果）
        self.git(target, 'switch', '-q', '-c', 'a')
        self.add_premise(target, '- **2026-12-08 API 的金鑰改放環境變數**：舊的 config.json 不再讀。見決策紀錄同日那一筆。')
        self.git(target, 'commit', '-qam', 'docs(history): 前提變更')
        self.git(target, 'switch', '-q', 'main')
        self.git(target, 'merge', '-q', '--ff-only', 'a')
        self.git(target, 'push', '-q', 'origin', 'main')
        context = self.facts_each(peer, **quiet)
        self.assertIn('本分支分出後 origin/main 的前提變了：2026-12-08 API 的金鑰改放環境變數', context)

        # 多筆時只印條數與最新一筆
        self.add_premise(target, '- **2026-12-09 資料庫改用 v2 schema**：舊欄位拿掉。')
        self.git(target, 'commit', '-qam', 'docs(history): 第二筆前提變更')
        self.git(target, 'push', '-q', 'origin', 'main')
        context = self.facts_each(peer, **quiet)
        self.assertIn('前提變了 2 筆，最新：2026-12-09 資料庫改用 v2 schema', context)
        self.assertNotIn('金鑰', context)

        # 所有可選的行都出現時仍守住 5 行：版本落後與家目錄 skill 不同併成一行
        (peer / '.claude/.bootstrap-version').write_text('2999-01-01', encoding='utf-8')
        home_skill = self.base / '.claude/skills/handoff'
        home_skill.mkdir(parents=True, exist_ok=True)
        (home_skill / 'SKILL.md').write_text('舊的\n', encoding='utf-8')
        context = self.facts_each(peer, **{'BOOTSTRAP_VERSION_CHECK': ''})
        self.assertIn('前提變了 2 筆', context)
        self.assertIn('共用制度落後', context)
        self.assertIn('handoff skill 不同', context)
        self.assertEqual(len(context.splitlines()), 5, context)

        # 在預設分支上不印；B 併進新的 main 之後也不再印
        self.git(peer, 'switch', '-q', 'main')
        self.git(peer, 'pull', '-q', '--ff-only')
        self.assertNotIn('前提', self.facts_each(peer, **quiet))
        self.git(peer, 'switch', '-q', 'b')
        self.git(peer, 'merge', '-q', '--no-edit', 'main')
        self.assertNotIn('前提', self.facts_each(peer, **quiet))

    @unittest.skipUnless(shutil.which('codex'), '這台機器沒有 codex CLI')
    def test_codex_rules_forbid_the_shared_rule_commands(self):
        """F42a 的 Codex 部分（不呼叫模型）：部署的 .codex/rules/handoff.rules 由 codex execpolicy 判讀。

        擋得下的是共用規則 6、7 寫得成指令開頭的操作；選項放在後面、git -C 擋不到，照實記在能力表。
        """
        target, done = self.install('rules')
        self.assertEqual(done.returncode, 0, done.stdout)
        rules = target / '.codex/rules/handoff.rules'

        def decision(*argv):
            # 用 which 的結果：Windows 上 npm 裝的是 codex.cmd，不經殼層時只寫 'codex' 找不到（2026-12-11）
            r = subprocess.run([shutil.which('codex'), 'execpolicy', 'check', '--rules', str(rules), '--', *argv],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, r.stderr)
            return json.loads(r.stdout).get('decision', 'allow')
        forbidden = [('git', 'reset', '--hard'), ('git', 'reset', '--hard', 'HEAD~1'),
                     ('git', 'push', '--force'), ('git', 'push', '-f', 'origin', 'main'),
                     ('git', 'push', '--force-with-lease'), ('git', 'branch', '-D', 'x'),
                     ('git', 'stash'), ('git', 'stash', 'pop'), ('git', 'clean', '-fdx'),
                     ('git', 'add', '-A'), ('git', 'add', '.'),
                     ('git', 'push', '-d', 'origin', 'x'), ('git', 'push', '--delete', 'origin', 'x'),
                     ('git', 'push', 'origin', '-d', 'x'), ('git', 'push', 'origin', '--delete', 'x')]
        allowed = [('git', 'push', 'origin', 'main'), ('git', 'add', 'src/a.py'), ('git', 'status'),
                   ('git', 'branch'), ('git', 'clean', '-n')]
        known_gaps = [('git', 'push', 'origin', 'main', '--force'), ('git', '-C', '.', 'reset', '--hard'),
                      ('git', 'push', 'origin', '+main'), ('git', 'push', 'origin', ':x')]
        for argv in forbidden:
            self.assertEqual(decision(*argv), 'forbidden', ' '.join(argv))
        for argv in allowed + known_gaps:
            self.assertEqual(decision(*argv), 'allow', ' '.join(argv))

    def test_claude_deny_rules_do_not_end_with_the_prefix_syntax(self):
        """Claude Code 把結尾的 `:*` 當前綴語法，`git push * :*` 擋不到刪遠端分支（Q88，2026-12-13 實測）。"""
        target, done = self.install('deny')
        self.assertEqual(done.returncode, 0, done.stdout)
        deny = json.loads((target / '.claude/settings.json').read_text(encoding='utf-8'))['permissions']['deny']
        self.assertEqual([rule for rule in deny if rule.endswith(':*)')], [])
        for tool in ('Bash', 'PowerShell'):
            self.assertIn(tool + '(git push * :**)', deny)

    def test_pre_push_blocks_only_when_all_three_conditions_hold(self):
        """兩種接線（Codex 的 .codex/hooks.json 與 payload；Codex 的工具名也是 Bash），F10b：預設分支、這次推送
        沒改 HANDOFF.md、origin 標記是已交棒 → 擋；只改一項就放行。兩種接線在同一份假專案的每個狀態各跑一次，
        結束碼要相同。"""
        target, remote = self.deployed_with_origin('prepush')

        def pre_push(command='git push origin main', cwd=target):
            runs = {tool: self.run_wiring(tool, 'PreToolUse', cwd, {'tool_name': 'Bash', 'tool_input': {'command': command}})
                    for tool in TOOLS}
            self.assertEqual(len({r.returncode for r in runs.values()}), 1,
                             {tool: (r.returncode, r.stdout + r.stderr) for tool, r in runs.items()})
            for r in runs.values():
                if r.returncode == 2:
                    self.assertTrue((r.stdout + r.stderr).strip(), '擋下時要說原因')
            return runs['claude']

        (target / 'README.md').write_text('沒寫開工標記的工作\n', encoding='utf-8')
        self.git(target, 'commit', '-qam', 'work without a marker')
        blocked = pre_push()
        self.assertEqual(blocked.returncode, 2, blocked.stdout + blocked.stderr)
        self.assertEqual(pre_push(cwd=target / 'docs').returncode, 2, '從子目錄推也要擋')
        self.assertEqual(pre_push('git status').returncode, 0, '不是推送就放行')

        # 只改一項：這次推送也包含交接檔的變更 → 不觸發
        self.set_busy(target, '`desk` ／ `Claude Code` ／ `s`，2026-12-08 10:00 (+08) 開工')
        self.git(target, 'commit', '-qam', 'chore(handoff): desk 開工')
        allowed = pre_push()
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)

        # 只改一項：推的不是預設分支 → 不觸發
        self.git(target, 'switch', '-qc', 'topic', 'HEAD~1')
        self.assertEqual(pre_push('git push origin topic').returncode, 0)

        # 只改一項：origin 上的標記已經是別人 → 不觸發（那是 A2.5 的事，不是這支 hook 的）
        self.git(target, 'switch', '-q', 'main')
        peer = self.base / 'peer'
        self.git(self.base, 'clone', '-q', str(remote), str(peer))
        self.set_busy(peer, '`laptop` ／ `Codex CLI` ／ `s`，2026-12-08 09:00 (+08) 開工')
        self.git(peer, 'commit', '-qam', 'chore(handoff): laptop 開工')
        self.git(peer, 'push', '-q', 'origin', 'main')
        self.git(target, 'fetch', '-q', 'origin')
        occupied = pre_push()
        self.assertEqual(occupied.returncode, 0, occupied.stdout + occupied.stderr)

    def test_pre_push_blocks_work_that_never_carried_a_claim(self):
        """F10b（Q144）：origin 是已交棒、整批提交都沒有開工標記 → 改了 HANDOFF.md 也擋，只推 HANDOFF.md 也擋
        （2026-12-19 的反例）；只改一項（其中一個提交寫過標記）就放行。兩種接線結果要相同。"""
        target, _ = self.deployed_with_origin('unclaimed')

        def code():
            runs = [self.run_wiring(tool, 'PreToolUse', target,
                                    {'tool_name': 'Bash', 'tool_input': {'command': 'git push origin main'}})
                    for tool in TOOLS]
            self.assertEqual(len({r.returncode for r in runs}), 1, [(r.returncode, r.stdout + r.stderr) for r in runs])
            if runs[0].returncode == 2:
                for r in runs:
                    self.assertIn('都沒有開工標記', r.stdout + r.stderr)
            return runs[0].returncode

        handoff = target / 'HANDOFF.md'
        with handoff.open('a', encoding='utf-8', newline='') as fh:
            fh.write('\n- 進度改了一行\n')
        self.git(target, 'commit', '-qam', 'docs: handoff only')
        self.assertEqual(code(), 2, '只推 HANDOFF.md 也要先開工')

        (target / 'README.md').write_text('沒開工就做的事\n', encoding='utf-8')
        self.git(target, 'commit', '-qam', 'work without a claim')
        self.assertEqual(code(), 2)

        released = handoff.read_text(encoding='utf-8')
        self.set_busy(target, '`desk` ／ `Antigravity CLI` ／ `s`，2026-12-23 10:00 (+08) 開工')
        self.git(target, 'commit', '-qam', 'chore(handoff): desk 開工')
        self.assertEqual(code(), 0, '補了開工標記就放行')
        handoff.write_text(released, encoding='utf-8', newline='')
        self.git(target, 'commit', '-qam', 'chore(handoff): 交棒')
        self.assertEqual(code(), 0, '開過工、最後已交棒也放行')

    def test_roadmap_multi_tables_and_legacy_column_migration(self):
        """路線圖「## 項目」分多張子表（### 分組）時每張都要讀、ID 跨子表不可重複；
        update 把舊欄名「誰」改成「誰能動」（通則 3）。"""
        target, _ = self.deployed_with_origin('roadmap_multi')
        rm = target / 'docs/roadmap.md'
        text = rm.read_text(encoding='utf-8')
        head = text.split('## 項目')[0]
        rm.write_text(
            head
            + '## 項目\n\n### 一、基礎\n\n'
            + '| ID | 項目 | 狀態 | 相依 | 優先 | 誰 |\n'
            + '|---|---|---|---|---|---|\n'
            + '| R1 | 第一項 | 通過 | 無 | P1 | AI |\n\n'
            + '### 二、進階\n\n'
            + '| ID | 項目 | 狀態 | 相依 | 優先 | 誰 |\n'
            + '|---|---|---|---|---|---|\n'
            + '| R2 | 第二項 | 未驗證 | R1 | P2 | AI |\n',
            encoding='utf-8',
            newline='',
        )
        hf = target / 'HANDOFF.md'
        hf.write_text(hf.read_text(encoding='utf-8').replace('## 目前進度\n', '## 目前進度\n\n- 正在做 R2。\n'),
                      encoding='utf-8', newline='')

        upd = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(upd.returncode, 0, upd.stdout + upd.stderr)
        migrated = rm.read_text(encoding='utf-8')
        self.assertEqual(migrated.count('| 誰能動 |'), 2)
        self.assertNotIn('| 誰 |', migrated)

        chk = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'],
                             cwd=target, capture_output=True, text=True)
        self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)

        # 反例：跨子表 ID 重複仍要擋下
        rm.write_text(migrated.replace('| R2 |', '| R1 |'), encoding='utf-8', newline='')
        bad = subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'],
                             cwd=target, capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)
        self.assertIn('ID 重複：R1', bad.stdout)

    def test_history_check_reads_all_versions_in_one_git_call(self):
        """歷史變長，叫 git 的次數不變；改舊筆、整份刪掉都抓得到，只換行末或只改狀態不算。"""
        target, _ = self.deployed_with_origin('hist_batch')
        hist = target / 'docs/history.md'
        probe = ("import importlib.util, json, subprocess\n"
                 "spec = importlib.util.spec_from_file_location('cs', 'tools/check_system.py')\n"
                 "cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)\n"
                 "calls, real = [], subprocess.run\n"
                 "subprocess.run = lambda *a, **k: calls.append(a) or real(*a, **k)\n"
                 "bad, why = cs.check_history_edits()\n"
                 "print(json.dumps([len(calls), bad, why]))\n")

        def save(text, subject):
            hist.write_bytes(text.encode('utf-8'))
            self.git(target, 'add', 'docs/history.md')
            self.git(target, 'commit', '-qm', subject)

        def check():
            done = subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=target, capture_output=True,
                                  text=True, encoding='utf-8')
            self.assertEqual(done.returncode, 0, done.stderr)
            return json.loads(done.stdout)

        self.git(target, 'config', 'core.autocrlf', 'false')
        (target / '.gitattributes').write_text('* -text\n', encoding='utf-8')
        text = hist.read_text(encoding='utf-8') + '\n- **甲**：初版。狀態：生效。\n'
        save(text, 'add')
        first = check()
        self.assertEqual(first[1:], [[], None])
        for n in range(6):
            text += '- **第 %d 筆**：內容。狀態：生效。\n' % n
            save(text, 'more %d' % n)
        text = text.replace('初版。狀態：生效。', '初版。狀態：已取代 → 乙。')
        save(text, 'status only')
        save(text.replace('\n', '\r\n'), 'crlf')
        self.assertEqual(check(), first)
        save(text.replace('初版', '改寫'), 'rewrite')
        self.git(target, 'rm', '-q', 'docs/history.md')
        self.git(target, 'commit', '-qm', 'gone')
        hist.parent.mkdir(exist_ok=True)
        save(text, 'back')
        _calls, bad, why = check()
        self.assertIsNone(why)
        self.assertEqual([line.split()[1] for line in bad], ['gone', 'rewrite'])

    def test_history_edit_ok_exempts_only_listed_commit(self):
        """HISTORY_EDIT_OK 只豁免列入的完整 commit hash，其他改了歷史舊筆的 commit 仍擋下。"""
        target, _ = self.deployed_with_origin('hist_ok')
        hist = target / 'docs/history.md'
        base = hist.read_text(encoding='utf-8')
        hist.write_text(base + '\n- **2026-12-18 測試決定**：初版。狀態：生效。\n', encoding='utf-8', newline='')
        self.git(target, 'commit', '-qam', 'docs: 新增決定')
        hist.write_text(base + '\n- **2026-12-18 測試決定**：改了舊筆正文。狀態：生效。\n', encoding='utf-8', newline='')
        self.git(target, 'commit', '-qam', 'docs: 改舊筆')
        edited_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=target, text=True).strip()

        def run_check():
            return subprocess.run([sys.executable, '-X', 'utf8', 'tools/check_system.py'],
                                  cwd=target, capture_output=True, text=True)

        # 未豁免 → 擋下
        r1 = run_check()
        self.assertEqual(r1.returncode, 2, r1.stdout + r1.stderr)
        self.assertIn('改了舊筆', r1.stdout)

        # 豁免錯的 hash → 仍擋下（反例）
        cs = target / 'tools/check_system.py'
        orig_cs = cs.read_text(encoding='utf-8')
        cs.write_text(orig_cs.replace('HISTORY_EDIT_OK = ()', "HISTORY_EDIT_OK = ('" + '0' * 40 + "',)", 1),
                      encoding='utf-8', newline='')
        r2 = run_check()
        self.assertEqual(r2.returncode, 2, r2.stdout + r2.stderr)
        self.assertIn('改了舊筆', r2.stdout)

        # 豁免正確的 hash → 放行
        cs.write_text(orig_cs.replace('HISTORY_EDIT_OK = ()', f"HISTORY_EDIT_OK = ('{edited_hash}',)", 1),
                      encoding='utf-8', newline='')
        r3 = run_check()
        self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)

    def test_update_seeds_missing_doc_guide_but_skips_other_missing_region_files(self):
        """舊專案升級缺 docs/doc-guide.md 時依範本建立初稿並填日期；其他缺檔的 regions 檔仍跳過不補裝。"""
        target, _ = self.deployed_with_origin('seed_guide')
        (target / 'docs/doc-guide.md').unlink()
        (target / 'docs/glossary.md').unlink()

        upd = self.bootstrap('update', '--target', str(target), '--write')
        self.assertEqual(upd.returncode, 0, upd.stdout + upd.stderr)
        guide = target / 'docs/doc-guide.md'
        self.assertTrue(guide.is_file())
        content = guide.read_text(encoding='utf-8')
        self.assertNotIn('{{' + 'TODAY}}', content)
        self.assertIn('### 文件設計原則', content)
        self.assertIn('## 專案文件', content)
        # 反例：其他缺檔的 regions 檔不補裝
        self.assertFalse((target / 'docs/glossary.md').exists())


if __name__ == '__main__':
    unittest.main()
