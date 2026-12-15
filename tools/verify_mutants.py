#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F29：驗證器每一項檢查的「停用證明」——停用那項檢查，它自己的反例就不該再被抓到。

`tools/verify_mutants.json` 每一筆把一項檢查停用（改掉檢查邏輯的一小段），並寫明受影響的
驗證器項目名稱。本程式把 repo 複製到暫存資料夾（含工作樹還沒提交的改動），套上那一筆、
需要時重生 bootstrap.py，跑一次 `tools/verify_bootstrap.py`，判定：

- killed：那一項變成 FAIL。它的反例原本被抓到，停用之後抓不到了，證明報告來自這項檢查；
- survived：那一項照樣通過。停用了也沒差，表示它的反例沒在測這段邏輯；
- stale：原文在目標檔裡不是恰好出現一次，這一筆要先更新才證明得了什麼；
- crashed：驗證器自己崩了，那一項根本沒跑到，要改成不會讓它崩的停用法。

有 `platform` 的那幾筆只在那個平台跑得到（例如 `windows`）；別的平台略過並列出，不算證明過。

全部 killed 才 exit 0。工作樹不會被改。每一筆跑一次完整驗證，所以不在
驗證器裡跑；驗證器只核對這份清單沒過期、列出還沒有停用證明的項目。

用法：
  python3 -X utf8 tools/verify_mutants.py              # 全部
  python3 -X utf8 tools/verify_mutants.py --only 交接   # 只跑檢查名稱含這段字的
  python3 -X utf8 tools/verify_mutants.py --jobs 3      # 同時跑幾筆（預設 2）

驗證器自己會開多個行程（VERIFY_JOBS，預設核心數的一半）；這裡把那一半平分給同時跑的幾筆，
合起來不超過核心數的一半（2026-12-10）。
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT / 'tools' / 'verify_mutants.json'
# 改了這些來源，bootstrap.py 要重生，否則「安裝程式由來源生成」會連帶 FAIL、蓋掉要看的訊號。
REBUILD = ('src/kit/', 'src/project_bootstrap/installer.py', 'tools/sync_project.py')
FAIL_LINE = re.compile(r'^\[ FAIL \] (.+?)(?:  — |$)', re.M)


def load(path=SPEC):
    return json.loads(path.read_text(encoding='utf-8'))


def runs_here(mutant):
    """這一筆的檢查在這個平台跑不跑得到；沒寫 platform 的每個平台都跑。"""
    return mutant.get('platform') in (None, 'windows' if os.name == 'nt' else 'posix')


def remove_tree(path):
    """Git for Windows 把物件檔設成唯讀，rmtree(ignore_errors=True) 會留下整個複本；先改可寫再刪。"""
    def retry(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
            func(target)
        except OSError:
            pass                                # 清不掉不影響判定
    shutil.rmtree(path, onerror=retry)


def stale(spec, root=ROOT):
    """原文不在目標檔恰好出現一次的那幾筆 → [(檢查名稱, 檔, 出現次數)]。"""
    out = []
    for m in spec['mutants']:
        try:
            n = (root / m['file']).read_text(encoding='utf-8').count(m['old'])
        except OSError:
            n = 0
        if n != 1:
            out.append((m['check'], m['file'], n))
    return out


def snapshot(dest):
    """repo 的複本：clone 一份，再蓋上工作樹裡改過與新增（未忽略）的檔，刪掉工作樹已刪的檔。"""
    subprocess.run(['git', 'clone', '-q', '--no-hardlinks', str(ROOT), str(dest)], check=True)
    listed = subprocess.run(['git', 'ls-files', '-z', '-m', '-o', '--exclude-standard'], cwd=ROOT,
                            capture_output=True, encoding='utf-8', check=True).stdout
    for rel in filter(None, listed.split('\0')):
        src = ROOT / rel
        if src.is_file():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel)
    # 刪掉的檔也要跟上：clone 帶著 HEAD 的版本，留著它，複本就不是工作樹的樣子。
    gone = subprocess.run(['git', 'diff', '--name-only', '-z', '--diff-filter=D', 'HEAD'], cwd=ROOT,
                          capture_output=True, encoding='utf-8', check=True).stdout
    for rel in filter(None, gone.split('\0')):
        if not (ROOT / rel).exists():
            (dest / rel).unlink(missing_ok=True)


def run_one(pristine, mutant, index):
    work = pathlib.Path(tempfile.mkdtemp(prefix='verify-mutant-%d-' % index))
    row = dict(mutant)
    try:
        shutil.copytree(pristine, work / 'repo', symlinks=True)
        repo = work / 'repo'
        target = repo / mutant['file']
        text = target.read_text(encoding='utf-8')
        if text.count(mutant['old']) != 1:
            row['outcome'] = 'stale'
            return row
        target.write_text(text.replace(mutant['old'], mutant['new'], 1), encoding='utf-8', newline='\n')
        if mutant['file'].startswith(REBUILD):
            subprocess.run([sys.executable, '-X', 'utf8', 'tools/build_kit.py'], cwd=repo,
                           capture_output=True, timeout=300)
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--quiet', '--full'],
                              cwd=repo, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=1800, env=dict(os.environ, VERIFY_JOBS=CHILD_JOBS[0]))
        failed = FAIL_LINE.findall(done.stdout)
        row['failed'] = failed
        if mutant['check'] in failed:
            row['outcome'] = 'killed'
        elif 'Traceback' in done.stdout + done.stderr:
            row['outcome'] = 'crashed'   # 驗證器自己崩了，那一項根本沒跑到，不算證明
        else:
            row['outcome'] = 'survived'
        return row
    except subprocess.TimeoutExpired:
        row['outcome'] = 'timeout'
        return row
    finally:
        remove_tree(work)


CHILD_JOBS = ['2']


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--only', help='只跑檢查名稱含這段字的')
    ap.add_argument('--jobs', type=int, default=2)
    args = ap.parse_args()
    CHILD_JOBS[0] = str(max(1, max(2, (os.cpu_count() or 2) // 2) // max(1, args.jobs)))
    spec = load()
    mutants = [m for m in spec['mutants'] if not args.only or args.only in m['check']]
    skipped = [m for m in mutants if not runs_here(m)]
    mutants = [m for m in mutants if runs_here(m)]
    for m in skipped:
        print('[ 略過 ] %s ← %s：只在 %s 跑得到，這次未驗證' % (m['check'], m['file'], m['platform']))
    if not mutants:
        print('沒有符合的 mutant')
        return 1
    holder = pathlib.Path(tempfile.mkdtemp(prefix='verify-mutants-'))
    try:
        snapshot(holder / 'repo')
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            rows = list(pool.map(lambda pair: run_one(holder / 'repo', pair[1], pair[0]), enumerate(mutants)))
    finally:
        remove_tree(holder)
    counts = {}
    for row in rows:
        counts[row['outcome']] = counts.get(row['outcome'], 0) + 1
        mark = '  ok  ' if row['outcome'] == 'killed' else row['outcome'].upper()
        extra = '' if row['outcome'] == 'killed' else '；FAIL 的是：%s' % ('、'.join(row.get('failed') or []) or '無')
        print('[%s] %s ← %s%s' % (mark, row['check'], row['file'], extra))
    ok = all(row['outcome'] == 'killed' for row in rows)
    print('結果：' + ('每一筆停用後那一項都 FAIL' if ok else '有存活、過期或逾時的 mutant'),
          json.dumps(counts, ensure_ascii=False, sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
