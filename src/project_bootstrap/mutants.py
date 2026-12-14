#!/usr/bin/env python3
"""F29／F49: rerunnable mutation checks for this repo's guards.

``mutants.json`` lists, per group of test modules, guard edits that remove or
weaken one check. Each mutant is applied to a fresh copy of ``src/`` and ``tests/``
in a temporary directory, the group's tests run, and the result is:

- killed: the tests fail, so the guard is really exercised;
- survived: the tests still pass, so the guard is untested or redundant;
- stale: the original text no longer occurs exactly once, so the spec must be
  updated before it proves anything;
- baseline-failed: the group's tests already fail without any mutant, so a failure
  afterwards would prove nothing.

Only an all-killed run exits 0. The working tree is never modified. This is
slow (one test run per mutant) and therefore not part of tools/run_tests.py by default.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def passes(python, tests, work, env):
    return subprocess.run([python, '-m', 'unittest', *tests], cwd=work, env=env,
                          capture_output=True, timeout=600).returncode == 0


def run(spec, source_root=ROOT, python=sys.executable, only=None):
    results = []
    with tempfile.TemporaryDirectory(prefix='bootstrap-mutants-') as directory:
        work = Path(directory)
        for part in ('src', 'tests'):
            shutil.copytree(source_root / part, work / part,
                            ignore=shutil.ignore_patterns('__pycache__'))
        env = {'PATH': os.environ.get('PATH', os.defpath), 'PYTHONDONTWRITEBYTECODE': '1',
               'HOME': directory, 'USERPROFILE': directory, 'PYTHONPATH': str(work / 'src')}
        if 'SYSTEMROOT' in os.environ:      # Windows: asyncio (unittest.mock) cannot load without it
            env['SYSTEMROOT'] = os.environ['SYSTEMROOT']
        for group in spec['groups']:
            if only and not set(only) & set(group['tests']):
                continue
            if not passes(python, group['tests'], work, env):
                results.extend({'file': mutant['file'], 'old': mutant['old'], 'tests': group['tests'],
                                'outcome': 'baseline-failed'} for mutant in group['mutants'])
                continue
            for mutant in group['mutants']:
                target = work / mutant['file']
                row = {'file': mutant['file'], 'old': mutant['old'], 'tests': group['tests']}
                try:
                    original = target.read_text(encoding='utf-8')
                except OSError:
                    row['outcome'] = 'stale'
                    results.append(row)
                    continue
                if original.count(mutant['old']) != 1:
                    row['outcome'] = 'stale'
                    results.append(row)
                    continue
                target.write_text(original.replace(mutant['old'], mutant['new'], 1),
                                  encoding='utf-8')
                try:
                    row['outcome'] = 'survived' if passes(python, group['tests'], work, env) else 'killed'
                except subprocess.TimeoutExpired:
                    row['outcome'] = 'killed-timeout'
                finally:
                    target.write_text(original, encoding='utf-8')
                results.append(row)
    counts = {}
    for row in results:
        counts[row['outcome']] = counts.get(row['outcome'], 0) + 1
    ok = bool(results) and all(row['outcome'].startswith('killed') for row in results)
    return {'ok': ok, 'counts': counts, 'results': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', default=str(Path(__file__).with_name('mutants.json')))
    parser.add_argument('--only', action='append', help='test module to limit the run to')
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding='utf-8'))
    report = run(spec, only=args.only)
    for row in report['results']:
        if not row['outcome'].startswith('killed'):
            first = row['old'].strip().splitlines()[0][:70]
            print(f"{row['outcome'].upper()}: {row['file']}: {first}")
    print('結果：' + ('全部擋下' if report['ok'] else '有存活、過期或對照組就失敗的 mutant'),
          json.dumps(report['counts'], sort_keys=True))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
