#!/usr/bin/env python3
"""This repo's test entry: the status index check and the whole unittest suite.

Exit 0 means the status index (docs/status.json) matches the requirements'
F IDs (docs/design/requirements.md since 2026-12-07, v4 phase 1) and every test passed. verify_bootstrap.py runs it on every
round (A4), so it needs plain Python only: test files that need a locked
third-party package start with NEEDS_UV_MARKER, are left out here and listed in
the report; ``uv run pytest`` runs them.

2026-11-18 (decision v3 Q46): renamed from the runner that carried the v2 name. The v2 prototype
report fields (strict_ready, the archive location, the ssh-keygen fingerprint
and the read-cost baseline) went with the archived v2 code.
"""
import argparse
import concurrent.futures
from datetime import datetime, timezone
import io
import json
import multiprocessing
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

from project_bootstrap.registry import validate  # noqa: E402
from verification.reads import exempt_reads  # noqa: E402

NEEDS_UV_MARKER = "raise unittest.SkipTest('needs "
# 讀本 repo 真文件的測試（2026-12-10 逐檔稽核）：verify_bootstrap.py 的快速驗證只跑這幾支與需求狀態表，
# 其餘測試的結果只隨程式而變，留給完整驗證。新增讀 repo 文件的測試要加進來；漏加的，run_unit 判那一個測試錯誤。
QUICK_TESTS = ('test_contradictions_repo', 'test_registry_repo', 'test_resume_repo', 'test_trail_repo')
# 部署驗證跑的測試：在暫存資料夾實跑建好的 bootstrap.py、部署出去的 hook、.gitignore 與交接程式（Q94、Q115）。
DEPLOYED_TESTS = ('test_bootstrap_repo', 'test_gitignore_repo', 'test_handoff_kit_turn_repo',
                  'test_handoff_program_repo')
BOOK = 'docs/design/requirements.md'
INDEX = 'docs/status.json'


def units(paths):
    """把要跑的測試切成可以分到不同行程的單位，照原本的順序。

    有 setUpModule 的模組整個一單位，有 setUpClass 的類別整個一單位（共用的準備只做一次），
    其餘每個測試一單位。單位用名稱表示，子行程自己載入。"""
    found = []
    for path in paths:
        name = 'tests.' + path.stem
        module = unittest.defaultTestLoader.loadTestsFromName(name)
        mod = sys.modules[name]
        if hasattr(mod, 'setUpModule') or hasattr(mod, 'tearDownModule'):
            found.append(name)
            continue
        for case in iter_cases(module):
            cls = type(case)
            shared = any(getattr(cls, n).__func__ is not getattr(unittest.TestCase, n).__func__
                         for n in ('setUpClass', 'tearDownClass'))
            unit = '%s.%s' % (name, cls.__name__) if shared else case.id()
            if unit not in found:
                found.append(unit)
    return found


def iter_cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from iter_cases(item)
        else:
            yield item


def run_unit(unit):
    stream = io.StringIO()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(unit)
    except Exception as e:  # 載入失敗算一個錯誤，不讓整批崩掉
        return (0, 0, 1, 0, False, '%s 載入失敗：%r\n' % (unit, e))
    with exempt_reads(ROOT) as read:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    if read and unit.split('.')[1] not in QUICK_TESTS:
        # 改了這些文件不會重跑完整驗證，這個測試的結果會被當成沒過期而沿用。
        stream.write('%s 讀了 %s：改讀暫存 fixture，或把這支測試加進 QUICK_TESTS\n' % (unit, '、'.join(sorted(read))))
        return (result.testsRun, len(result.failures), len(result.errors) + 1, len(result.skipped),
                False, stream.getvalue())
    return (result.testsRun, len(result.failures), len(result.errors), len(result.skipped),
            result.wasSuccessful(), stream.getvalue())


# 拆成單一測試或單一類別分批跑的模組：只影響快慢，不影響跑了哪些測試（2026-12-10 實測這三支最慢）。
SPLIT_MODULES = ('test_bootstrap_repo', 'test_surfaces_repo', 'test_repo_handoff_repo', 'test_handoff_program_repo',
                 'test_handoff_faults_repo', 'test_handoff_kit_turn_repo')


def discover(scope='full'):
    """scope：full 全部、quick 只有 QUICK_TESTS、deployed 只有 DEPLOYED_TESTS。→ (要跑的測試檔, 要外部套件、這裡不跑的測試檔)。"""
    only = {'quick': QUICK_TESTS, 'deployed': DEPLOYED_TESTS}.get(scope)
    needs_uv, paths = [], []
    for path in sorted((ROOT / 'tests').glob('test_*.py')):
        if NEEDS_UV_MARKER in path.read_text(encoding='utf-8'):
            needs_uv.append('tests/' + path.name)
        elif only is None or path.stem in only:
            paths.append(path)
    return paths, needs_uv


def batches(paths):
    """給 verify_bootstrap.py 分到行程池用：SPLIT_MODULES 每個單位一批，其餘每個模組一批。"""
    out = []
    for path in paths:
        if path.stem in SPLIT_MODULES:
            out.extend([unit] for unit in units([path]))
        else:
            out.append(['tests.' + path.stem])
    # 共用 setUpClass 的整個類別通常最久，先送出，免得最後才開跑拖長總時間。
    return sorted(out, key=lambda batch: not batch[0].rsplit('.', 1)[-1][:1].isupper())


def registry_errors():
    data = json.loads((ROOT / INDEX).read_text(encoding='utf-8'))
    return validate(data, (ROOT / BOOK).read_text(encoding='utf-8'), ROOT)


def problem_output(parts):
    """只列有問題的單位，避免成功紀錄擠掉前面的失敗案例。unittest 視跳過為成功。"""
    return ''.join(output for _, failed, errors, skipped, ok, output in parts
                   if failed or errors or skipped or not ok)


def build_report(parts, errors, needs_uv, scope='full'):
    run, failed, errored, skipped = (sum(part[i] for part in parts) for i in range(4))
    passed = not errors and all(part[4] for part in parts)
    return {'schema': 2, 'acquired_at': datetime.now(timezone.utc).isoformat(),
            'passed': passed, 'registry_errors': errors,
            'tests': {'run': run, 'failed': failed, 'errors': errored, 'skipped': skipped,
                      'needs_uv': needs_uv if scope == 'full' else [], 'scope': scope}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--json', action='store_true', help='print the structured report')
    parser.add_argument('--quick', action='store_true',
                        help='只跑 QUICK_TESTS（讀本 repo 文件的測試）與需求狀態表')
    parser.add_argument('--jobs', type=int, default=1,
                        help='同時跑幾個行程（預設 1，照舊在本行程依序跑）')
    parser.add_argument('--units', help='給 verify_bootstrap.py 用：JSON 清單，只跑這幾個單位、印每個單位的結果')
    args = parser.parse_args(argv)
    if args.units is not None:
        print(json.dumps([run_unit(unit) for unit in json.loads(args.units)], ensure_ascii=False))
        return 0
    errors = registry_errors()
    stream = io.StringIO()
    scope = 'quick' if args.quick else 'full'
    paths, needs_uv = discover(scope)
    if args.jobs > 1:
        # 2026-12-10：分到多個行程跑，縮短的是等待；每個單位照樣跑完，結果照原順序合起來。
        with concurrent.futures.ProcessPoolExecutor(
                max_workers=args.jobs, mp_context=multiprocessing.get_context('spawn')) as pool:
            parts = list(pool.map(run_unit, units(paths)))
    else:
        suite = unittest.TestSuite()
        for path in paths:
            suite.addTests(unittest.defaultTestLoader.loadTestsFromName('tests.' + path.stem))
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        parts = [(result.testsRun, len(result.failures), len(result.errors), len(result.skipped),
                  result.wasSuccessful(), '')]
    for part in parts:
        stream.write(part[5])
    report = build_report(parts, errors, needs_uv, scope)
    passed = report['passed']
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(stream.getvalue().rstrip())
        for error in errors:
            print('ERROR:', error)
        print('測試套件與需求狀態表：' + ('通過' if passed else '不通過'))
    if not passed:
        if args.json:
            print(stream.getvalue(), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
