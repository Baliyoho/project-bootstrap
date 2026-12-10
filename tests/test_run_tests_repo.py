"""tools/run_tests.py 的並行切分：切成的單位合起來剛好是整套測試，一個不漏、不重複（2026-12-10）。"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class UnitSplitTests(unittest.TestCase):
    def test_units_cover_the_whole_suite_once(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import run_tests
        finally:
            sys.path.remove(str(ROOT / 'tools'))
        paths = [p for p in sorted((ROOT / 'tests').glob('test_*.py'))
                 if run_tests.NEEDS_UV_MARKER not in p.read_text(encoding='utf-8')]
        whole = []
        for path in paths:
            whole += [case.id() for case in run_tests.iter_cases(
                unittest.defaultTestLoader.loadTestsFromName('tests.' + path.stem))]
        split = []
        for unit in run_tests.units(paths):
            split += [case.id() for case in run_tests.iter_cases(unittest.defaultTestLoader.loadTestsFromName(unit))]
        self.assertEqual(sorted(split), sorted(whole))
        self.assertEqual(len(split), len(set(split)))
        self.assertIn('tests.test_surfaces_repo.RepoSurfaceTests', run_tests.units(paths))
        batched = []
        for batch in run_tests.batches(paths):
            for unit in batch:
                batched += [case.id() for case in run_tests.iter_cases(unittest.defaultTestLoader.loadTestsFromName(unit))]
        self.assertEqual(sorted(batched), sorted(whole))


if __name__ == '__main__':
    unittest.main()
