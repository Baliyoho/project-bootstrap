#!/usr/bin/env python3
"""本 repo 接棒與提交的機械步驟，一次做完，少來回幾次（2026-12-10 效率改進 A3、A4）。

  python3 -X utf8 tools/repo_handoff.py takeover
  python3 -X utf8 tools/repo_handoff.py commit -m "訊息" 檔案 [檔案 ...]
  python3 -X utf8 tools/repo_handoff.py commit -F - 檔案 [檔案 ...] < 訊息

takeover：fetch 一次，印 git 狀態、origin 上的 HANDOFF.md 全文；本機跟 origin 一致、工作樹乾淨時接著跑驗證器
  （--quiet），印結束碼與秒數。只讀，不 pull、不寫檔。結束碼：驗證器的結束碼；git 狀態不正常或 fetch 失敗是 3，
  這時沒跑驗證器。判讀與要不要停下來交給 AGENTS.md 共用規則 3、4。
commit：fetch 確認本機不落後；逐檔 git add 指定的檔（不用 -A），staged 清單裡有沒指定的檔就停；印 staged 清單；
  跑 verify_bootstrap.py --staged --quiet，不是 0 就停（staged 保留）；commit、push 到 origin 同名分支（push 前
  hook 照跑）；再 fetch，印本機與 origin 的 commit 和 origin 上的「工作中」。任何一步失敗就停在那裡、結束碼非 0，
  不 reset、不 force、不 stash。
"""
import argparse
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
STOP = 3


def git(*args, check=False):
    done = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if check and done.returncode:
        raise SystemExit('git %s 失敗：%s' % (' '.join(args), (done.stderr or done.stdout).strip()))
    return done


def out(*args):
    return git(*args, check=True).stdout.strip()


def state():
    """回傳 (分支, 落後, 領先, 未提交清單)；fetch 或 origin 分支有問題時回傳 None 並印原因。"""
    branch = out('rev-parse', '--abbrev-ref', 'HEAD')
    if git('fetch', '--quiet', 'origin').returncode:
        print('[git] fetch origin 失敗：不知道本機是不是最新')
        return None
    counts = git('rev-list', '--left-right', '--count', 'origin/%s...HEAD' % branch)
    if counts.returncode:
        print('[git] origin 上沒有分支 %s' % branch)
        return None
    behind, ahead = (int(n) for n in counts.stdout.split())
    dirty = [line for line in git('status', '--porcelain', '--untracked-files=all').stdout.splitlines() if line]
    return branch, behind, ahead, dirty


def origin_busy(branch):
    text = git('show', 'origin/%s:HANDOFF.md' % branch).stdout
    lines = [line for line in text.splitlines() if '**工作中**' in line]
    return lines


def verify(*extra):
    began = time.monotonic()
    done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--quiet', *extra],
                          cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    kept = [line for line in done.stdout.splitlines() if line.strip() and not line.startswith('重生骨架於')]
    print('\n'.join(kept))
    if done.stderr.strip():
        print(done.stderr.strip())
    print('[verify] exit=%d，%.0f 秒' % (done.returncode, time.monotonic() - began))
    return done.returncode


def takeover(_args):
    now = state()
    if now is None:
        return STOP
    branch, behind, ahead, dirty = now
    print('[git] 分支 %s；本機落後 origin %d 個 commit、領先 %d 個；HEAD %s，origin %s' % (
        branch, behind, ahead, out('rev-parse', '--short', 'HEAD'), out('rev-parse', '--short', 'origin/' + branch)))
    print('[git] 未提交或未追蹤 %d 個檔%s' % (len(dirty), ('：' + '；'.join(dirty[:10])) if dirty else ''))
    print('[git] 最近 commit（origin）：')
    print(out('log', '--oneline', '-3', 'origin/' + branch))
    print('[handoff] 以下是 origin/%s 的 HANDOFF.md' % branch)
    print(git('show', 'origin/%s:HANDOFF.md' % branch).stdout.rstrip())
    if behind or ahead or dirty:
        print('[verify] 沒跑：本機跟 origin 不一致或有未提交的檔，先依共用規則 4 判讀')
        return STOP
    return verify()


def commit(args):
    if args.m is None and args.F is None:
        raise SystemExit('要給 -m 或 -F')
    message = args.m if args.m is not None else (
        sys.stdin.read() if args.F == '-' else pathlib.Path(args.F).read_text(encoding='utf-8'))
    if not message.strip():
        raise SystemExit('commit 訊息是空的')
    now = state()
    if now is None:
        return STOP
    branch, behind, _ahead, _dirty = now
    if behind:
        print('[git] 本機落後 origin %d 個 commit：先同步再提交，沒有改任何東西' % behind)
        return STOP
    wanted = set()
    for name in args.files:
        path = pathlib.Path(name).resolve()
        if git('add', '--', str(path)).returncode:
            print('[git] git add %s 失敗' % name)
            return STOP
        wanted.add(path.relative_to(ROOT).as_posix())
    staged = out('diff', '--cached', '--name-only').splitlines()
    extra = [name for name in staged if name not in wanted
             and not any(name.startswith(w.rstrip('/') + '/') for w in wanted)]
    print('[staged] ' + ('、'.join(staged) if staged else '（空）'))
    if not staged:
        print('[git] 沒有可提交的改動')
        return STOP
    if extra:
        print('[git] staged 裡有沒指定的檔：%s；停下來，staged 保留' % '、'.join(extra))
        return STOP
    code = verify('--staged')
    if code:
        print('[commit] 驗證沒過，沒有 commit；staged 保留')
        return code
    done = subprocess.run(['git', 'commit', '-q', '-F', '-'], cwd=ROOT, input=message, text=True,
                          encoding='utf-8', capture_output=True)
    if done.returncode:
        print('[commit] 失敗：' + (done.stderr or done.stdout).strip())
        return STOP
    print('[commit] ' + out('log', '--oneline', '-1'))
    push = git('push', 'origin', 'HEAD:refs/heads/' + branch)
    if push.returncode:
        print('[push] 失敗，commit 留在本機：' + (push.stderr or push.stdout).strip())
        return STOP
    git('fetch', '--quiet', 'origin')
    head, remote = out('rev-parse', '--short', 'HEAD'), out('rev-parse', '--short', 'origin/' + branch)
    print('[push] HEAD %s，origin/%s %s%s' % (head, branch, remote, '' if head == remote else '（不一致）'))
    print('[handoff] origin 上的 ' + ('；'.join(origin_busy(branch)) or '讀不到「工作中」那一行'))
    return 0 if head == remote else STOP


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='cmd', required=True)
    sub.add_parser('takeover')
    c = sub.add_parser('commit')
    c.add_argument('-m')
    c.add_argument('-F')
    c.add_argument('files', nargs='+')
    args = parser.parse_args()
    return {'takeover': takeover, 'commit': commit}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
