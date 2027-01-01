#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F29：驗證器每一項檢查的「停用證明」——停用那項檢查，它自己的反例就不該再被抓到。

`tools/verify_mutants.json` 每一筆把一項檢查停用（改掉檢查邏輯的一小段），並寫明受影響的
驗證器項目名稱與產生它的步驟。本程式把 repo 複製到暫存資料夾（含工作樹還沒提交的改動），套上那一筆、
需要時重生 bootstrap.py，用 `tools/verify_bootstrap.py --step` 只跑那一步，判定：

- killed：那一項變成 FAIL。它的反例原本被抓到，停用之後抓不到了，證明報告來自這項檢查；
- survived：那一項照樣通過。停用了也沒差，表示它的反例沒在測這段邏輯；
- stale：原文在目標檔裡不是恰好出現一次，這一筆要先更新才證明得了什麼；
- crashed：驗證器自己崩了，那一項根本沒跑到，要改成不會讓它崩的停用法；
- baseline：什麼都沒停用時，單獨跑那一步就沒有通過，這時的 FAIL 證明不了什麼，先修好再跑。

有 `platform` 的那幾筆只在那個平台跑得到（例如 `windows`）；別的平台略過並列出，不算證明過。

全部 killed 才 exit 0。工作樹不會被改。驗證器只核對這份清單沒過期、步驟沒寫錯、列出還沒有停用證明的
項目，不在裡面實跑。2027-01-01 以前每一筆都重跑整套驗證，全套要約 100 分鐘；別的步驟跟那一項過不過無關，
所以改成只跑一步，並先在沒停用的複本上確認每一步單獨跑會通過。

用法：
  python3 -X utf8 tools/verify_mutants.py              # 全部
  python3 -X utf8 tools/verify_mutants.py --only 交接   # 只跑檢查名稱含這段字的
  python3 -X utf8 tools/verify_mutants.py --jobs 3      # 同時跑幾筆（預設核心數的一半）

每一筆只開一個行程（VERIFY_JOBS=1），所以同時跑的行程數就是 --jobs。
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
OK_LINE = re.compile(r'^\[(?:  ok  | 提醒 )\] (.+?)(?:  — |$)', re.M)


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


def misplaced(spec, produced):
    """step 沒寫、或不是產生那一項的步驟 → [(檢查名稱, 真的步驟, 寫的)]。produced：項目 → 產生它的步驟；這次沒跑到的不判。"""
    return [(m['check'], '、'.join(sorted(produced[m['check']])), m.get('step') or '（沒寫）')
            for m in spec['mutants'] if m['check'] in produced and produced[m['check']] != {m.get('step')}]


def judge(check, output):
    """停用之後那一步的輸出 → killed／crashed／survived。"""
    if check in FAIL_LINE.findall(output):
        return 'killed'
    return 'crashed' if 'Traceback' in output else 'survived'   # 崩了＝那一項根本沒跑到，不算證明


def sound(check, output):
    """沒停用時單獨跑那一步，那一項要真的跑到而且通過。"""
    return check in OK_LINE.findall(output) and check not in FAIL_LINE.findall(output)


def run_step(repo, step):
    done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--step', step],
                          cwd=repo, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', timeout=1800, env=dict(os.environ, VERIFY_JOBS='1'))
    return done.stdout + done.stderr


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
        output = run_step(repo, mutant['step'])
        row['failed'] = FAIL_LINE.findall(output)
        row['outcome'] = judge(mutant['check'], output)
        return row
    except subprocess.TimeoutExpired:
        row['outcome'] = 'timeout'
        return row
    finally:
        remove_tree(work)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--only', help='只跑檢查名稱含這段字的')
    ap.add_argument('--jobs', type=int, default=max(2, (os.cpu_count() or 2) // 2))
    args = ap.parse_args()
    spec = load()
    mutants = [m for m in spec['mutants'] if not args.only or args.only in m['check']]
    skipped = [m for m in mutants if not runs_here(m)]
    mutants = [m for m in mutants if runs_here(m)]
    for m in skipped:
        print('[ 略過 ] %s ← %s：只在 %s 跑得到，這次未驗證' % (m['check'], m['file'], m['platform']))
    if not mutants:
        print('沒有符合的 mutant')
        return 1
    unnamed = [m['check'] for m in mutants if not m.get('step')]
    if unnamed:
        print('這幾筆沒寫 step（產生那一項的步驟函式）：' + '、'.join(unnamed))
        return 1
    holder = pathlib.Path(tempfile.mkdtemp(prefix='verify-mutants-'))
    try:
        snapshot(holder / 'repo')
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            def control(step):
                try:
                    return run_step(holder / 'repo', step)
                except subprocess.TimeoutExpired:
                    return ''                   # 沒有輸出＝沒通過，那幾筆判 baseline
            steps = sorted({m['step'] for m in mutants})
            plain = dict(zip(steps, pool.map(control, steps)))

            def one(pair):
                index, mutant = pair
                if not sound(mutant['check'], plain[mutant['step']]):
                    return dict(mutant, outcome='baseline', failed=FAIL_LINE.findall(plain[mutant['step']]))
                return run_one(holder / 'repo', mutant, index)
            rows = list(pool.map(one, enumerate(mutants)))
    finally:
        remove_tree(holder)
    counts = {}
    for row in rows:
        counts[row['outcome']] = counts.get(row['outcome'], 0) + 1
        mark = '  ok  ' if row['outcome'] == 'killed' else row['outcome'].upper()
        extra = '' if row['outcome'] == 'killed' else '；FAIL 的是：%s' % ('、'.join(row.get('failed') or []) or '無')
        print('[%s] %s ← %s%s' % (mark, row['check'], row['file'], extra))
    ok = all(row['outcome'] == 'killed' for row in rows)
    print('結果：' + ('每一筆停用後那一項都 FAIL' if ok else '有不算證明的 mutant（存活、過期、崩潰、逾時或對照沒過）'),
          json.dumps(counts, ensure_ascii=False, sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
