"""tools/sync_project.py 的已發布版本快取（2026-12-10）：讀快取跟重算的結果一樣；快取壞掉或鍵對不上就重算，
不會拿錯的內容當可信來源。快取放在暫存資料夾，不碰本 repo 的 .git/。"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PublishedCacheTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import sync_project
        finally:
            sys.path.remove(str(ROOT / 'tools'))
        self.sp = sync_project
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='sync-cache-'))
        real = sync_project.git_output

        def fake(project, *args):
            if args == ('rev-parse', '--git-common-dir'):
                return str(self.tmp)
            out = real(project, *args)
            if args[:2] == ('log', '--format=%H'):
                # 只取最近兩個版本，重算一次不到 0.1 秒；快取的邏輯跟歷史長短無關。
                return '\n'.join(out.splitlines()[:2])
            return out
        self.real, sync_project.git_output = real, fake
        self.cache = self.tmp / sync_project.PUBLISHED_CACHE

    def tearDown(self):
        self.sp.git_output = self.real
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cached_equals_recomputed_and_bad_cache_is_ignored(self):
        cold = self.sp.history_published()
        self.assertTrue(self.cache.exists())
        self.assertTrue(any(cold.values()))
        self.assertEqual(self.sp.history_published(), cold)
        data = json.loads(self.cache.read_text(encoding='utf-8'))
        poisoned = {'key': 'not-the-key', 'digests': {rel: ['forged'] for rel in data['digests']}}
        self.cache.write_text(json.dumps(poisoned), encoding='utf-8')
        self.assertEqual(self.sp.history_published(), cold)
        self.cache.write_text('{not json', encoding='utf-8')
        self.assertEqual(self.sp.history_published(), cold)


if __name__ == '__main__':
    unittest.main()
