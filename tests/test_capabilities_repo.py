"""On this repo: the kit tables are rendered from src/kit/capabilities.json."""

import copy
from pathlib import Path
import sys
import unittest

from project_bootstrap import capabilities as cap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import build_kit  # noqa: E402


class KitBuildTests(unittest.TestCase):
    def test_build_refuses_an_unexpanded_table(self):
        with self.assertRaises(build_kit.KitError):
            build_kit.build('a\n<!-- kit-table: tools -->\n', {})

    def test_bad_matrix_stops_the_kit_build(self):
        with self.assertRaises(build_kit.KitError):
            build_kit.expand_tables('<!-- kit-table: tools -->\n', '{"schema": 1}')


class RepoMatrixTests(unittest.TestCase):
    def setUp(self):
        self.data = cap.read_matrix()

    def test_kit_table_comes_from_the_matrix(self):
        raw, _ = build_kit.load_raw()
        self.assertEqual(raw.count('<!-- kit-table: '), 1)
        prose, files = build_kit.load_source()
        built = build_kit.build(prose, files)
        # 2026-11-18 (decision v3 Q50): the package text is no longer committed; it is built in memory.
        self.assertEqual(built, build_kit.kit_text())
        self.assertFalse((ROOT / 'PROJECT-BOOTSTRAP.md').exists())
        for line in cap.render_table(self.data):
            self.assertIn(line, built)
        changed = copy.deepcopy(self.data)
        cap.cell(changed, 'codex', 'macos', 'pre-push-hook')['evidence'] = '改過'
        self.assertNotEqual(build_kit.build(cap.render_tables(raw, changed), files), built)

    def test_columns_cover_q119(self):
        self.assertEqual(list(self.data['tools'].values()), ['Claude Code', 'Codex CLI', 'Antigravity CLI', 'Antigravity App'])
        self.assertEqual(list(self.data['platforms'].values()), ['macOS', 'Windows'])
        self.assertEqual(cap.render_table(self.data)[0], '| 機制 | Claude Code | Codex CLI | Antigravity |')

    def test_no_windows_cell_passes_without_a_windows_run(self):
        # 期 2 寫入時 Windows 兩欄都還沒實跑；有人改成通過時，這裡提醒要附 Windows 的證據。
        for entry in self.data['cells']:
            if entry['platform'] == 'windows' and entry['status'] != '未驗證':
                self.assertIn('Windows', entry['evidence'], entry)


if __name__ == '__main__':
    unittest.main()
