"""tools/release.py：發布步驟在沙箱 repo 實跑（bare origin、假的驗證器），專案清單用真的部署包裝兩個專案。

照路線圖期 4 的退出條件：驗證失敗不打標籤並報錯；通過時紀錄有受驗 commit、版本與結果；快轉合併沿用受驗紀錄、
帶進新內容的合併對標籤要指的 commit 重驗；兩個專案沿用同一份共用驗證結果、各自的部署結果另查。
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'src'))

import release  # noqa: E402
from project_bootstrap import installer  # noqa: E402

ENV = {'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.invalid', 'GIT_COMMITTER_NAME': 't',
       'GIT_COMMITTER_EMAIL': 't@example.invalid', 'BOOTSTRAP_VERSION_CHECK': 'off'}
# 假的驗證器：結束碼從 repo 外的檔讀，每跑一次記一行受驗的 commit。
STUB = '''import os, pathlib, subprocess, sys
lab = pathlib.Path(os.environ['RELEASE_LAB'])
code = int((lab / 'exit').read_text())
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
with open(lab / 'runs', 'a') as fh:
    fh.write(head + ' ' + ' '.join(sys.argv[1:]) + '\\n')
print('判定：' + {0: '通過——假的', 1: '未驗證——假的'}.get(code, '未達成——假的'))
sys.exit(code)
'''


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lab = Path(tmp.name).resolve()
        patch = mock.patch.dict(os.environ, dict(ENV, RELEASE_LAB=str(self.lab)))
        patch.start()
        self.addCleanup(patch.stop)

    def git(self, *args, cwd=None):
        done = subprocess.run(['git', *args], cwd=cwd or self.repo, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def call(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            code = release.main([str(a) for a in args])
        return code, shown.getvalue()


class ReleaseTest(Sandbox):
    def setUp(self):
        super().setUp()
        self.repo = self.lab / 'repo'
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.git('init', '-q', '--bare', str(self.lab / 'origin.git'))
        self.git('remote', 'add', 'origin', str(self.lab / 'origin.git'))
        for rel, text in (('VERSION', '2030-01-02.1\n'), ('bootstrap.py', 'x = 1\n'),
                          ('tools/verify_bootstrap.py', STUB), ('docs/note.md', 'a\n'), ('tools/build_kit.py', '')):
            self.write(rel, text)
        self.deployed()
        self.commit('init')
        self.git('push', '-q', 'origin', 'main')
        self.verdict(0)
        for name, value in (('ROOT', self.repo), ('environment', lambda: {'os': 'test'})):
            patch = mock.patch.object(release, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def deployed(self, names=('macOS', 'Windows'), result='通過', content=b'x = 1\n'):
        """兩個平台對這份部署內容的驗證紀錄（F35）。"""
        self.write('docs/deploy-verified.json', json.dumps([
            {'platform': name, 'scope': release.deploy_records.SCOPES[name][0], 'result': result,
             'bootstrap_sha256': hashlib.sha256(content).hexdigest(), 'verified_at': 't'} for name in names]))

    def test_tag_needs_both_platforms_for_the_same_content(self):
        for names, more, word in ((('macOS',), {}, '沒有 Windows'), (('Windows',), {}, '沒有 macOS'),
                                  (('macOS', 'Windows'), {'result': '未達成'}, '未達成'),
                                  (('macOS', 'Windows'), {'content': b'y'}, '沒有 macOS')):
            with self.subTest(names=names, more=more):
                self.deployed(names, **more)
                self.commit('records')
                status, shown = self.call('tag')
                self.assertEqual(status, 2)
                self.assertIn(word, shown)
        self.assertEqual((self.git('tag'), self.runs()), ('', []), '沒打標籤，也不先跑驗證')
        self.deployed()
        self.commit('records')
        self.assertEqual(self.call('tag')[0], 0)
        self.assertEqual([one['platform'] for one in self.records()[0]['platforms']], ['macOS', 'Windows'])

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')

    def commit(self, message):
        self.git('add', '--all')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def verdict(self, code):
        (self.lab / 'exit').write_text(str(code))

    def runs(self):
        path = self.lab / 'runs'
        return [line.split()[0] for line in path.read_text().splitlines()] if path.exists() else []

    def branch_commit(self):
        self.git('switch', '-q', '-c', 'next')
        self.write('docs/note.md', 'b\n')
        return self.commit('next')

    def records(self):
        return json.loads((self.repo / 'docs/releases.json').read_text(encoding='utf-8'))

    def test_failed_or_incomplete_verification_never_tags(self):
        for code, result in ((2, '未達成'), (1, '未驗證')):
            self.verdict(code)
            status, shown = self.call('tag')
            self.assertEqual(status, 2)
            self.assertIn('不打標籤', shown)
            self.assertEqual(self.git('tag'), '')
            self.assertFalse((self.repo / 'docs/releases.json').exists())
            self.assertEqual(release.load(release.local_path())[-1]['result'], result)

    def test_record_has_commit_version_and_result_and_nothing_is_pushed(self):
        head = self.git('rev-parse', 'HEAD')
        self.assertEqual(self.call('verify')[0], 0)
        status, shown = self.call('tag')
        self.assertEqual(status, 0, shown)
        [row] = self.records()
        self.assertEqual((row['verified_commit'], row['tagged_commit'], row['version'], row['tag'], row['result']),
                         (head, head, '2030-01-02.1', 'v2030-01-02.1', '通過'))
        for key in ('tree', 'verified_at', 'environment', 'command', 'scope', 'bootstrap_sha256', 'verdict'):
            self.assertTrue(row[key], key)
        self.assertEqual(self.git('rev-parse', 'v2030-01-02.1^{commit}'), head)
        message = self.git('tag', '-l', '--format=%(contents:body)', 'v2030-01-02.1')
        self.assertEqual(json.loads(message), row)
        self.assertEqual(self.git('ls-remote', '--tags', 'origin'), '')
        self.assertEqual(self.runs(), [head], '同一個 commit 不重驗')
        self.assertIn('--full', (self.lab / 'runs').read_text())

    def test_fast_forward_merge_reuses_the_record(self):
        verified = self.branch_commit()
        self.call('verify')
        self.git('switch', '-q', 'main')
        self.git('merge', '-q', '--ff-only', 'next')
        self.assertEqual(self.call('tag')[0], 0)
        self.assertEqual(self.runs(), [verified])

    def test_merge_commit_with_the_same_tree_reuses_and_keeps_both_hashes(self):
        verified = self.branch_commit()
        self.call('verify')
        self.git('switch', '-q', 'main')
        self.git('merge', '-q', '--no-ff', '-m', 'merge', 'next')
        head = self.git('rev-parse', 'HEAD')
        self.assertEqual(self.call('tag')[0], 0)
        self.assertEqual(self.runs(), [verified])
        self.assertEqual((self.records()[0]['verified_commit'], self.records()[0]['tagged_commit']), (verified, head))

    def merge_with_new_content(self):
        verified = self.branch_commit()
        self.call('verify')
        self.git('switch', '-q', 'main')
        self.write('docs/fix.md', 'fix\n')
        self.commit('fix on main')
        self.git('merge', '-q', '--no-ff', '-m', 'merge', 'next')
        return verified, self.git('rev-parse', 'HEAD')

    def test_merge_with_new_content_is_verified_again(self):
        verified, head = self.merge_with_new_content()
        self.assertEqual(self.call('tag')[0], 0)
        self.assertEqual(self.runs(), [verified, head])
        self.assertEqual(self.records()[0]['verified_commit'], head)

    def test_merge_with_new_content_that_fails_is_not_tagged(self):
        self.merge_with_new_content()
        self.verdict(2)
        self.assertEqual(self.call('tag')[0], 2)
        self.assertEqual(self.git('tag'), '')

    def test_a_later_failure_cancels_an_earlier_pass(self):
        self.call('verify')
        self.verdict(2)
        self.call('verify')
        self.assertEqual(self.call('tag')[0], 2)
        self.assertEqual(self.git('tag'), '')

    def interrupted(self):
        """標籤打好之後、寫發布紀錄時失敗。"""
        real = release.os.replace

        def broken(source, target):
            if Path(target).name == 'releases.json':
                raise OSError('磁碟滿了')
            return real(source, target)
        with mock.patch.object(release.os, 'replace', broken):
            self.assertEqual(self.call('tag')[0], 2)
        self.assertEqual(self.git('tag'), 'v2030-01-02.1')
        self.assertFalse((self.repo / 'docs/releases.json').exists())
        self.assertEqual(self.git('status', '--porcelain'), '', '失敗不留暫存檔')
        return json.loads(self.git('tag', '-l', '--format=%(contents:body)', 'v2030-01-02.1'))

    def test_interrupted_release_is_completed_from_the_tag(self):
        row = self.interrupted()
        before = self.git('rev-parse', 'refs/tags/v2030-01-02.1')
        runs = self.runs()
        self.write('docs/later.md', 'x\n')      # 之後 main 又往前走也補得回來
        self.commit('later')
        status, shown = self.call('tag')
        self.assertEqual(status, 0, shown)
        self.assertIn('補寫', shown)
        self.assertEqual(self.records(), [row])
        self.assertEqual((self.git('rev-parse', 'refs/tags/v2030-01-02.1'), self.runs()), (before, runs), '不重打、不重驗')
        status, shown = self.call('tag')
        self.assertEqual(status, 2)
        self.assertIn('發布紀錄也在', shown)
        self.assertEqual(self.records(), [row])

    def test_recovery_after_the_tag_was_pushed(self):
        row = self.interrupted()
        self.git('push', '-q', 'origin', 'refs/tags/v2030-01-02.1')
        status, shown = self.call('tag')
        self.assertEqual((status, self.records()), (0, [row]), shown)
        self.assertIn('已經在 origin 上', shown)

    def test_recovery_refuses_what_does_not_match(self):
        row = self.interrupted()
        name = 'v2030-01-02.1'
        self.git('push', '-q', 'origin', 'refs/tags/' + name)
        for changed in (dict(row, result='未達成'), dict(row, version='2030-01-01.1'), dict(row, tagged_commit='0' * 40),
                        dict(row, tree='0' * 40), {'tag': name}):
            self.git('tag', '-f', '-a', name, '-m', name + '\n\n' + json.dumps(changed, ensure_ascii=False))
            self.assertEqual(self.call('tag')[0], 2, changed)
        self.git('tag', '-f', '-a', name, '-m', name + '\n\n' + json.dumps(row, ensure_ascii=False) + '\n')
        self.assertIn('不是同一個', self.call('tag')[1])
        self.assertFalse((self.repo / 'docs/releases.json').exists())
        self.git('push', '-q', '-f', 'origin', 'refs/tags/' + name)
        self.write('docs/releases.json', json.dumps([dict(row, verdict='別的')]))
        self.assertIn('不覆寫', self.call('tag')[1])
        self.assertEqual(self.records()[0]['verdict'], '別的')

    def test_preconditions(self):
        self.write('stray.txt', 'x\n')
        self.assertIn('不乾淨', self.call('verify')[1])
        self.assertIn('不乾淨', self.call('tag')[1])
        (self.repo / 'stray.txt').unlink()
        self.assertEqual(self.runs(), [])
        self.git('switch', '-q', '-c', 'side')
        self.assertIn('只在 main', self.call('tag')[1])
        self.git('switch', '-q', 'main')
        self.git('tag', 'v2030-01-02.1')
        self.assertIn('本機已經有標籤', self.call('tag')[1])
        self.git('push', '-q', 'origin', 'refs/tags/v2030-01-02.1')
        self.git('tag', '-d', 'v2030-01-02.1')
        self.assertIn('origin 已經有標籤', self.call('tag')[1])
        self.git('remote', 'set-url', 'origin', str(self.lab / 'missing.git'))
        self.assertEqual(self.call('tag')[0], 2, '連不上 origin 就不打')
        self.assertEqual(self.runs(), [])


@unittest.skipIf(sys.version_info < installer.MIN_PY, 'bootstrap.py needs Python 3.12+')
class ProjectsTest(Sandbox):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(release, 'RELEASES', str(self.lab / 'releases.json'))
        patch.start()
        self.addCleanup(patch.stop)
        answers = self.lab / 'answers.json'
        answers.write_text(json.dumps({'PROJECT_NAME': '沙箱', 'ONELINER': '', 'GH_OWNER': 'example-owner',
                                       'GH_REPO': 'example-repo', 'GH_VISIBILITY': 'private', 'LANG': '繁體中文',
                                       'TZ': 'Asia/Taipei', 'SECRETS': '.env', 'RUNTIME_DIRS': 'data/',
                                       'STACK_DIRS': '', 'VERIFY_TARGETS': '', 'FORBIDDEN_OPS': ''}), encoding='utf-8')
        for name in ('one', 'two'):
            target = self.lab / name
            done = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'bootstrap.py'), '--target', str(target),
                                   '--answers', str(answers), '--non-interactive'], capture_output=True, text=True,
                                  encoding='utf-8') if target.mkdir() is None else None
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.git('add', '--all', cwd=target)
            self.git('commit', '-q', '-m', 'init', cwd=target)
        self.inventory = self.lab / 'list.json'
        self.inventory.write_text(json.dumps([{'path': 'one', 'status': 'active'}, {'path': 'two', 'status': 'active'},
                                              {'path': 'old', 'status': 'archived'}]), encoding='utf-8')

    def states(self):
        code, shown = self.call('projects', self.inventory)
        found = {Path(line.split('　')[1]).name: (line.split('　')[0], line)
                 for line in shown.splitlines() if line.startswith(('已確認　', '待確認　', '已完結　'))}
        return code, found

    def publish(self, **more):
        row = {'version': release.version(), 'tag': 'v' + release.version(), 'verified_commit': 'c' * 40,
               'verified_at': '2030-01-02T03:04:05+08:00', 'result': '通過', 'scope': release.SCOPE,
               'environment': {'os': 'TestOS 1'},
               'bootstrap_sha256': hashlib.sha256((ROOT / 'bootstrap.py').read_bytes()).hexdigest()}
        Path(release.RELEASES).write_text(json.dumps([dict(row, **more)]), encoding='utf-8')

    def test_list_matches_reality_and_confirmation_is_per_project(self):
        code, found = self.states()
        self.assertEqual((code, found['one'][0], found['two'][0], found['old'][0]), (1, '待確認', '待確認', '已完結'))
        self.publish()
        before = self.git('status', '--porcelain', '--untracked-files=all', '--ignored', cwd=self.lab / 'one')
        code, shown = self.call('projects', self.inventory, '--confirm', self.lab / 'one')
        self.assertEqual(code, 0, shown)
        for word in ('沿用', 'v' + release.version(), 'cccccccccccc', '2030-01-02T03:04:05+08:00', release.SCOPE, 'TestOS 1'):
            self.assertIn(word, shown)
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all', '--ignored', cwd=self.lab / 'one'), before)
        code, found = self.states()
        self.assertEqual((code, found['one'][0], found['two'][0]), (1, '已確認', '待確認'))
        self.assertEqual(self.call('projects', self.inventory, '--confirm', self.lab / 'two')[0], 0)
        self.assertEqual(self.states()[0], 0)

        # 確認之後實況變了：改了共用區、或本 repo 跳版，都要變回待確認。
        agents = self.lab / 'one' / 'AGENTS.md'
        text = agents.read_text(encoding='utf-8')
        agents.write_text(text.replace('### 共用規則', '### 共用規則（改）'), encoding='utf-8', newline='\n')
        self.assertIn('更新預演還有', self.states()[1]['one'][1])
        agents.write_text(text, encoding='utf-8', newline='\n')
        with mock.patch.object(release, 'version', lambda: '2099-01-01.1'):
            code, found = self.states()
            self.assertEqual((found['one'][0], found['two'][0]), ('待確認', '待確認'))

    def test_missing_or_misplaced_files_after_confirmation_are_pending(self):
        """2026-12-14：更新預演略過缺檔、搬移也沒算進去，HANDOFF.md 不見都還是「已確認」。"""
        one = self.lab / 'one'
        self.assertEqual(self.call('projects', self.inventory, '--confirm', one)[0], 0)
        self.assertEqual(self.states()[1]['one'][0], '已確認')
        for rel, why in (('.claude/hooks/pre-push-handoff.sh', 'check_system.py 沒通過'),
                         ('.claude/skills/handoff/mode-b.md', 'check_system.py 沒通過'),
                         ('HANDOFF.md', 'check_system.py 沒通過'),
                         ('tools/check_system.py', '沒有 tools/check_system.py')):
            with self.subTest(missing=rel):
                (one / rel).unlink()
                state, line = self.states()[1]['one']
                self.assertEqual(state, '待確認')
                self.assertIn(why, line)
                self.git('checkout', '-q', '--', rel, cwd=one)
        (one / 'ARCHITECTURE.md').rename(one / 'ARCHITECT.md')
        state, line = self.states()[1]['one']
        self.assertEqual(state, '待確認')
        self.assertIn('ARCHITECT.md（要搬到新位置）', line)
        code, shown = self.call('projects', self.inventory, '--confirm', one)
        self.assertEqual(code, 2, shown)
        self.assertIn('ARCHITECT.md（要搬到新位置）', shown)
        (one / 'ARCHITECT.md').rename(one / 'ARCHITECTURE.md')
        self.assertEqual(self.states()[1]['one'][0], '已確認', '復原後不必重新確認')

    def test_shared_result_is_not_reused_without_a_matching_record(self):
        for more in (None, {'bootstrap_sha256': '0'}, {'version': '2000-01-01.1'}, {'result': '未驗證'}):
            if more is not None:
                self.publish(**more)
            code, shown = self.call('projects', self.inventory, '--confirm', self.lab / 'one')
            self.assertEqual(code, 0, shown)
            self.assertIn('[共用部分] 未驗證', shown)
            self.assertEqual(json.loads(self.inventory.read_text(encoding='utf-8'))[0]['confirmed']['shared'], '未驗證')

    def test_broken_project_cannot_be_confirmed(self):
        (self.lab / 'one' / 'docs' / 'roadmap.md').unlink()
        code, shown = self.call('projects', self.inventory, '--confirm', self.lab / 'one')
        self.assertEqual(code, 2, shown)
        self.assertEqual(self.states()[1]['one'][0], '待確認')
        self.assertEqual(self.call('projects', self.inventory, '--confirm', self.lab / 'elsewhere')[0], 2)


if __name__ == '__main__':
    unittest.main()
