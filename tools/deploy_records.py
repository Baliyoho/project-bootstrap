#!/usr/bin/env python3
"""部署內容的驗證紀錄：發出去之前，macOS 完整驗證與 Windows 部署驗證都要通過（需求 F35，Q94）。

  python3 -X utf8 tools/deploy_records.py           看現在這份部署內容有哪些紀錄，只讀；缺一筆結束碼 1
  python3 -X utf8 tools/deploy_records.py verify    在這個平台驗一次，結果寫進 docs/deploy-verified.json（要另外提交）

部署內容以 bootstrap.py 的 SHA-256 辨認：它內嵌全部範本與安裝、更新程式，版本號也寫在裡面，所以先跳版、重生再驗。
macOS 跑 `verify_bootstrap.py --full`，Windows 跑 `verify_bootstrap.py --deployed`；沒通過也記，最近一筆才算數。
同一份內容在這個平台已有通過紀錄就沿用，加 --force 才重跑。

擋的地方：`release.py tag`、`sync_project.py --write`、`repo_handoff.py` 推上 main。它們只認已提交（HEAD 裡）的紀錄。
Windows 那一筆由 Windows 上的 session 接棒時由 `repo_handoff.py takeover --claim` 自動跑，交棒時提交。
直接下 git 指令，或拿 `bootstrap.py update` 更新專案，這裡擋不到。

結束碼：0 通過或兩筆都齊；1 未驗證或缺紀錄；2 未達成或前提不符。
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import platform
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECORDS = 'docs/deploy-verified.json'
HERE = {'darwin': 'macOS', 'win32': 'Windows'}.get(sys.platform)
SCOPES = {'macOS': ('完整驗證', '--full'), 'Windows': ('部署驗證', '--deployed')}
RESULTS = {0: '通過', 1: '未驗證'}


class Stop(Exception):
    """前提不符：印原因、結束碼 2。"""


def interpreter():
    """照實記這次用哪個指令名跑的：Windows 上是 `python`，`python3` 在那裡是 Store 替身。"""
    return pathlib.PureWindowsPath(sys.executable).stem      # 兩種斜線都認得


def run(command, root):
    return subprocess.run(command, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace')


def git(root, *args):
    done = run(['git', *args], root)
    if done.returncode:
        raise Stop('git %s 失敗：%s' % (' '.join(args), (done.stderr or done.stdout).strip()))
    return done.stdout.strip()


def digest(root=ROOT):
    path = root / 'bootstrap.py'
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def parse(text):
    """紀錄檔的內容 → 每筆的清單；壞掉就停，不當成沒有紀錄。"""
    try:
        rows = json.loads(text)
        if isinstance(rows, list) and all(isinstance(row, dict) for row in rows):
            return rows
    except ValueError:
        pass
    raise Stop('%s 讀不懂，先修好再繼續' % RECORDS)


def committed(root=ROOT):
    """HEAD 裡的紀錄；工作樹裡還沒提交的不算。"""
    done = run(['git', 'show', 'HEAD:' + RECORDS], root)
    return parse(done.stdout) if not done.returncode else []


def local(root=ROOT):
    path = root / RECORDS
    return parse(path.read_text(encoding='utf-8')) if path.exists() else []


def latest(rows, name, wanted):
    """這個平台對這份部署內容最近一次的紀錄；之後沒過的蓋過先前通過的。"""
    found = [row for row in rows if row.get('platform') == name and row.get('scope') == SCOPES[name][0]
             and row.get('bootstrap_sha256') == wanted]
    return found[-1] if found else None


def passed(rows, name, wanted):
    row = latest(rows, name, wanted)
    return row if row and row.get('result') == '通過' else None


def source_problem(root=ROOT):
    """bootstrap.py 是不是由現在的來源生成的；不是的話，驗過的跟要發的就不是同一份。"""
    done = run([sys.executable, '-X', 'utf8', 'tools/build_kit.py', '--check'], root)
    if done.returncode:
        return 'bootstrap.py 跟來源對不上，先跑 tools/build_kit.py 重生：' + (done.stdout or done.stderr).strip()[:300]
    return ''


def missing(root=ROOT):
    """→ 現在這份部署內容還不能發出去的原因；空清單才可以。"""
    wanted = digest(root)
    if wanted is None:
        return ['找不到 bootstrap.py']
    problem = source_problem(root)
    if problem:
        return [problem]
    rows, reasons = committed(root), []
    for name, (scope, _flag) in SCOPES.items():
        row = latest(rows, name, wanted)
        if row is None:
            reasons.append('沒有 %s %s的紀錄（部署內容 %s）' % (name, scope, wanted[:12]))
        elif row.get('result') != '通過':
            reasons.append('%s %s的結果是「%s」（部署內容 %s）' % (name, scope, row.get('result'), wanted[:12]))
    return reasons


def pair(root=ROOT):
    """兩個平台通過的那兩筆；先用 missing() 確認齊了。"""
    rows, wanted = committed(root), digest(root)
    return [passed(rows, name, wanted) for name in SCOPES]


def describe(root=ROOT):
    wanted = digest(root)
    if wanted is None:
        return '[deploy] 沒有 bootstrap.py'
    rows = committed(root)
    states = [(name, latest(rows, name, wanted)) for name in SCOPES]
    note = '' if all(row for _, row in states) else '（這是發布用的紀錄，準備發布才需要；平常的驗證不寫在這裡）'
    return '[deploy] 部署內容 %s：%s%s' % (wanted[:12], '；'.join(
        '%s %s' % (name, '%s %s（%s）' % (row['scope'], row.get('result'), row.get('verified_at')) if row else
                   SCOPES[name][0] + '沒有紀錄') for name, row in states), note)


def environment(root):
    return {'os': '%s %s %s' % (platform.system(), platform.release(), platform.machine()),
            'python': platform.python_version(), 'git': git(root, '--version')}


def unclean(root):
    """紀錄檔以外還沒提交的東西。"""
    lines = run(['git', '-c', 'core.quotePath=false', 'status', '--porcelain', '--untracked-files=all'], root).stdout
    return [line for line in lines.splitlines() if line and line[3:] != RECORDS]


def verify(root=ROOT, name=HERE, force=False):
    """在這個平台驗一次並寫進紀錄檔；→ 結束碼。"""
    if name not in SCOPES:
        raise Stop('只在 macOS 與 Windows 驗，這台是 %s' % platform.system())
    wanted = digest(root)
    if wanted is None:
        raise Stop('找不到 bootstrap.py')
    scope, flag = SCOPES[name]
    rows = local(root)
    if passed(rows, name, wanted) and not force:
        print('[deploy] 沿用：這份部署內容在 %s 已通過%s（%s）' % (name, scope, passed(rows, name, wanted)['verified_at']))
        return 0
    dirty = unclean(root)
    if dirty:
        raise Stop('工作樹不乾淨，驗的就不是 commit 的內容：' + '；'.join(dirty[:10]))
    problem = source_problem(root)
    if problem:
        raise Stop(problem)
    commit = git(root, 'rev-parse', 'HEAD')
    command = ['tools/verify_bootstrap.py', flag, '--quiet']
    done = run([sys.executable, '-X', 'utf8', *command], root)
    print((done.stdout + done.stderr).strip())
    if git(root, 'rev-parse', 'HEAD') != commit or digest(root) != wanted or unclean(root):
        raise Stop('驗證途中 commit 或檔案變了，這次結果不算')
    verdict = [line for line in done.stdout.splitlines() if line.startswith('判定：')]
    code = done.returncode if verdict or done.returncode else 1      # 沒有判定行的 0 不算通過
    row = {'platform': name, 'scope': scope, 'bootstrap_sha256': wanted,
           'version': (root / 'VERSION').read_text(encoding='utf-8').strip(), 'result': RESULTS.get(code, '未達成'),
           'verdict': verdict[-1] if verdict else '（沒有判定行，結束碼 %d）' % done.returncode,
           'verified_commit': commit, 'verified_at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
           'environment': environment(root), 'command': ' '.join([interpreter(), '-X', 'utf8', *command])}
    path = root / RECORDS
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(rows + [row], ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('[deploy] %s %s：%s，寫進 %s，要提交才算數' % (name, scope, row['result'], RECORDS))
    return code if code in RESULTS else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command')
    sub.add_parser('verify').add_argument('--force', action='store_true', help='已有通過紀錄也重跑')
    args = parser.parse_args(argv)
    try:
        if args.command == 'verify':
            return verify(ROOT, HERE, args.force)
        print(describe(ROOT))
        reasons = missing(ROOT)
        print('\n'.join('還不能發出去：' + reason for reason in reasons) or '兩筆都通過，可以發出去')
        return 1 if reasons else 0
    except (Stop, OSError) as error:
        print('🔴 %s' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
