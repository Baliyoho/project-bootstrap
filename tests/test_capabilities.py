"""F47: the capability matrix — three tool columns, a row per mechanism and platform, D2 verdicts with evidence."""

import copy
import unittest
from unittest import mock

from project_bootstrap import capabilities as cap
from project_bootstrap.capabilities import MatrixError


def synthetic():
    cells = []
    for mechanism in ('hooks', 'push'):
        for tool in ('a', 'b', 'antigravity-cli', 'antigravity-app'):
            for platform in ('mac', 'win'):
                cells.append({'mechanism': mechanism, 'tool': tool, 'platform': platform, 'status': '未驗證'})
    cells[0].update(status='通過', evidence='measured on 1.2')
    cells[1]['note'] = 'not run on win'
    cells[6].update(status='未達成', evidence='hook never fired on 3.0')
    return {'schema': 2,
            'tools': {'a': 'Tool A', 'b': 'Tool B',
                      'antigravity-cli': 'Antigravity CLI', 'antigravity-app': 'Antigravity App'},
            'platforms': {'mac': 'Mac', 'win': 'Win'},
            'mechanisms': {'hooks': 'Hooks', 'push': 'Push guard'},
            'cells': cells}


class ValidateTests(unittest.TestCase):
    def broken(self, change, message):
        data = synthetic()
        change(data)
        with self.assertRaisesRegex(MatrixError, message):
            cap.validate(data)

    def test_synthetic_is_valid(self):
        cap.validate(synthetic())

    def test_every_cell_exactly_once(self):
        self.broken(lambda d: d['cells'].pop(), 'cells missing: push/antigravity-app/win')
        self.broken(lambda d: d['cells'].append(copy.deepcopy(d['cells'][0])), 'appears twice')
        self.broken(lambda d: d['cells'][0].update(tool='c'), 'unknown row or column')

    def test_only_the_three_verdicts(self):
        for bad in ('supported', 'missing', '通過了', ''):
            self.broken(lambda d, bad=bad: d['cells'][2].update(status=bad), 'status must be one of')

    def test_verdicts_need_evidence_and_unverified_has_none(self):
        self.broken(lambda d: d['cells'][0].pop('evidence'), 'evidence must be non-empty')
        self.broken(lambda d: d['cells'][6].update(evidence=' '), 'evidence must be non-empty')
        self.broken(lambda d: d['cells'][2].update(evidence='docs say so'), 'cannot carry evidence')

    def test_four_surfaces_and_known_keys(self):
        self.broken(lambda d: d['tools'].update(c='Tool C'), 'exactly four surfaces')
        self.broken(lambda d: d['cells'][0].update(basis='docs'), 'unknown keys')
        self.broken(lambda d: d.update(schema=1), 'schema must be 2')
        self.broken(lambda d: d['cells'][0].update(evidence='a | b'), 'newline or \\|')
        self.broken(lambda d: d.update(extra=1), 'top-level keys')
        self.broken(lambda d: d.update(platforms={}), 'platforms must be a non-empty object')
        self.broken(lambda d: d['cells'][1].update(note=' '), 'note must be non-empty')


class RenderTests(unittest.TestCase):
    def test_rows_are_mechanism_by_platform(self):
        lines = cap.render_table(cap.validate(synthetic()))
        self.assertEqual(lines[:3], ['| 機制 | Tool A | Tool B | Antigravity |', '|---|---|---|---|',
                                     '| Hooks（Mac） | 通過：measured on 1.2 | 未驗證 | CLI：未驗證<br>App：未達成：hook never fired on 3.0 |'])
        self.assertEqual(lines[3], '| Hooks（Win） | 未驗證：not run on win | 未驗證 | CLI：未驗證<br>App：未驗證 |')
        self.assertEqual(len(lines), 2 + 4)

    def test_table_used_exactly_once(self):
        data = cap.validate(synthetic())
        prose = 'a\n<!-- kit-table: tools -->\nb'
        self.assertIn('| Push guard（Win） |', cap.render_tables(prose, data))
        for bad in ('a\n', prose + '\n<!-- kit-table: tools -->', '<!-- kit-table: other -->'):
            with self.assertRaises(MatrixError, msg=bad):
                cap.render_tables(bad, data)


class UnsupportedTests(unittest.TestCase):
    def test_only_unlisted_tools_and_failed_cells_are_skipped(self):
        data = cap.validate(synthetic())
        with mock.patch.dict(cap.SURFACE_TOOL, {'a-cli': 'a', 'b-cli': 'b'}):
            self.assertIsNone(cap.unsupported(data, 'a-cli', 'hooks', 'mac'))      # 通過
            self.assertIsNone(cap.unsupported(data, 'a-cli', 'hooks', 'win'))      # 未驗證 is still run
            self.assertIn('hook never fired', cap.unsupported(data, 'antigravity-app', 'hooks', 'mac'))
        self.assertIn('能力表不列', cap.unsupported(data, 'unknown-cli', 'hooks', 'mac'))
        with mock.patch.dict(cap.SURFACE_TOOL, {'c-cli': 'c'}):                    # 對得到工具名、表裡卻沒有那一欄
            self.assertIn('能力表不列', cap.unsupported(data, 'c-cli', 'hooks', 'mac'))

    def test_this_platform_follows_the_os(self):
        for name, row in (('nt', 'windows'), ('posix', 'macos')):
            with mock.patch.object(cap.os, 'name', name):
                self.assertEqual(cap.this_platform(), row)


if __name__ == '__main__':
    unittest.main()
