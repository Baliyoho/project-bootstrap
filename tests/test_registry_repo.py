"""registry and the test-entry report check on this repo's real files.

Kept apart from test_registry so mutation runs, which copy only src/ and tests/,
never depend on the repo's documents (2026-11-17, v3 Q39). The requirements read
here are v4 (2026-12-07, v4 phase 1).
"""
import copy
import importlib.util
import json
from pathlib import Path
import re
import unittest

from project_bootstrap.registry import CELLS, GRID, requirement_ids, validate

ROOT = Path(__file__).resolve().parents[1]
BOOK = 'docs/design/requirements.md'


class RepoRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.decision = (ROOT / BOOK).read_text(encoding='utf-8')
        cls.data = json.loads((ROOT / 'docs/status.json').read_text(encoding='utf-8'))

    def test_decision_and_registry_cover_same_stable_ids(self):
        ids = requirement_ids(self.decision)
        self.assertTrue(ids)
        self.assertCountEqual(ids, [row['id'] for row in self.data['requirements']])
        self.assertIn(f'全部 {len(ids)} 個 F ID', self.data['authority'])
        self.assertEqual(validate(self.data, self.decision, ROOT), [])

    def test_cell_ledger_matches_the_recorded_batches(self):
        """Q86: one row per scenario, tool and platform, each pointing at a batch of that tool and platform."""
        ledger = json.loads((ROOT / CELLS).read_text(encoding='utf-8'))
        results = (ROOT / 'experiments/handoff-ab/V4-RESULTS.md').read_text(encoding='utf-8')
        numbers = ('', *'一二三四五六七八九', '十', *('十' + n for n in '一二三四五六七八九'))
        keys = [(c['scenario'], c['tool'], c['platform']) for c in ledger['cells']]
        scenarios = {key[0] for key in keys}
        self.assertEqual(sorted(keys), sorted((s, *g) for s in scenarios for g in GRID))
        for need in ledger['needs'].values():
            self.assertLessEqual(set(need.get('state', []) + need.get('reviewed', [])), scenarios)
        for cell in ledger['cells']:
            with self.subTest(cell=cell):
                section = re.search(r'^## \S+ 第%s批：(.*?)(?=^## |\Z)' % numbers[cell['batch']], results, re.M | re.S)
                self.assertIsNotNone(section)
                title = section.group(1).splitlines()[0]
                self.assertIn({'claude': 'Claude Code', 'codex': 'Codex CLI'}[cell['tool']], title)
                self.assertIn({'macos': 'macOS', 'windows': 'Windows'}[cell['platform']], title)
                self.assertIn(cell['commit'], section.group(1))

    def test_real_registry_still_rejects_a_missing_row(self):
        data = copy.deepcopy(self.data)
        data['requirements'].pop()
        self.assertTrue(validate(data, self.decision, ROOT))

    def test_test_entry_report_rejects_empty_skipped_or_failed_report(self):
        spec = importlib.util.spec_from_file_location('verifier_for_test', ROOT / 'tools/verify_bootstrap.py')
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        report = {'passed': True, 'registry_errors': [],
                  'tests': {'run': 1, 'failed': 0, 'errors': 0, 'skipped': 0, 'needs_uv': []}}
        self.assertEqual(verifier.tests_report_problem(report), '')
        for change in ('empty', 'skip', 'failed', 'not-passed', 'registry', 'needs-uv-missing'):
            mutant = copy.deepcopy(report)
            if change == 'empty':
                mutant['tests']['run'] = 0
            elif change == 'skip':
                mutant['tests']['skipped'] = 1
            elif change == 'failed':
                mutant['tests']['failed'] = 1
            elif change == 'not-passed':
                mutant['passed'] = False
            elif change == 'registry':
                mutant['registry_errors'] = ['F1 缺 scope']
            else:
                mutant['tests'].pop('needs_uv')
            with self.subTest(change=change):
                self.assertTrue(verifier.tests_report_problem(mutant))


if __name__ == '__main__':
    unittest.main()
