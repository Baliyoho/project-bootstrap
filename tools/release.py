#!/usr/bin/env python3
"""發布步驟與專案清單（實施計畫 I9；需求 F35、F30、F24、F40、D4）。

  python3 -X utf8 tools/release.py verify                      對目前的 commit 跑完整驗證，記在本機
  python3 -X utf8 tools/release.py tag                         在 main 上打 v<VERSION> 標籤並寫發布紀錄；不推送
  python3 -X utf8 tools/release.py projects 清單.json           列出每個部署專案的版本與「已確認／待確認」，只讀
  python3 -X utf8 tools/release.py projects 清單.json --confirm 專案路徑   查那一個專案，過了才記成已確認

verify：工作樹要乾淨，跑 `verify_bootstrap.py --full`。結束碼 0 才算通過；結果連同 commit、tree、版本、時間與
  環境記在 `.git/release-verified.json`（只在本機，換機器就重驗）。
tag：先核對兩個平台的紀錄（F35，Q94）：現在這份部署內容要有已提交的 macOS 完整驗證與 Windows 部署驗證通過紀錄，
  由 `tools/deploy_records.py` 寫在 `docs/deploy-verified.json`，缺一筆就不打。標籤要指的是 main 的 HEAD。它跟受驗的 commit 相同、或兩者的 tree 相同（合併沒帶進新內容），就沿用那筆紀錄並
  記下兩個 hash；不同就對 HEAD 重驗。沒通過就報錯、不打標籤。紀錄寫進標籤訊息，並加進 `docs/releases.json`
  （標籤之後的 commit 才提交它，所以標籤指的內容就是受驗的內容）。標籤打好、紀錄卻沒寫進去時，重跑 tag：
  核對既有標籤裡的紀錄，對得上就只補寫 `docs/releases.json`，不重打、不重驗。推送標籤是對外發布，要使用者另外同意，本程式不推。
projects：清單就是 `sync_project.py --inventory` 那一份私人清單，不進公開 repo；確認結果記在同一列的 `confirmed`。
  已確認＝確認時的版本、專案現在的版本與本 repo 的 VERSION 都相同，而且現在更新預演沒有東西要改或搬、
  專案自己的 check_system.py 現在也通過；其餘都是待確認。更新預演遇到缺檔只略過不報（同步不做補裝），缺檔靠後者抓。
  --confirm 只查各專案自己的部分：版本、更新預演、它自己的 check_system.py。共用部分的驗證沿用發布紀錄，並印出
  來源、取得時間與適用範圍；沒有對得上的發布紀錄時，共用部分標未驗證。不改專案的任何檔。

結束碼：0 完成；1 清單裡有待確認；2 沒通過或前提不符。
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import deploy_records  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = 'main'
RELEASES = 'docs/releases.json'
CHECKER = 'tools/check_system.py'
LOCAL = 'release-verified.json'
VERSION_FORM = re.compile(r'\d{4}-\d{2}-\d{2}(\.\d+)?')
DEPLOYED = re.compile(r'<!-- 共用制度開始 source: \S+ v(\S+)')
SCOPE = '共用部分（範本與 bootstrap.py）在 environment 與 platforms 所列的環境；各專案的部署結果與專案差異另查'


class Stop(Exception):
    """前提不符或沒通過：印原因、結束碼 2。"""


def git(*args, cwd=None, check=True):
    done = subprocess.run(['git', *args], cwd=cwd or ROOT, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if check and done.returncode:
        raise Stop('git %s 失敗：%s' % (' '.join(args), (done.stderr or done.stdout).strip()))
    return done.stdout.strip() if check else done


def version():
    text = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    if not VERSION_FORM.fullmatch(text):
        raise Stop('VERSION 不是 YYYY-MM-DD.N 的格式：%s' % text)
    return text


def clean():
    dirty = git('status', '--porcelain', '--untracked-files=all')
    if dirty:
        raise Stop('工作樹不乾淨，受驗的內容就不是 commit 的內容：\n' + dirty)


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def environment():
    import verify_bootstrap
    return verify_bootstrap.environment_fingerprint()


def local_path():
    base = pathlib.Path(git('rev-parse', '--git-common-dir'))
    return (base if base.is_absolute() else ROOT / base) / LOCAL


def load(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else []


def save(path, rows):
    part = path.with_name(path.name + '.tmp')
    try:
        with open(part, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(json.dumps(rows, ensure_ascii=False, indent=1) + '\n')
        os.replace(part, path)
    except OSError:
        part.unlink(missing_ok=True)      # 留著會讓工作樹不乾淨，下一次重跑被擋
        raise


def verify():
    """對 HEAD 跑完整驗證並記錄；沒通過也記，再報錯。"""
    clean()
    commit = git('rev-parse', 'HEAD')
    command = ['tools/verify_bootstrap.py', '--full', '--quiet']
    done = subprocess.run([sys.executable, '-X', 'utf8', *command], cwd=ROOT, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    print(done.stdout.strip())
    if done.stderr.strip():
        print(done.stderr.strip())
    clean()
    if git('rev-parse', 'HEAD') != commit:
        raise Stop('驗證途中 HEAD 變了，這次結果不算')
    verdict = [line for line in done.stdout.splitlines() if line.startswith('判定：')]
    row = {'version': version(), 'verified_commit': commit, 'tree': git('rev-parse', commit + '^{tree}'),
           'result': {0: '通過', 1: '未驗證'}.get(done.returncode, '未達成'),
           'verdict': verdict[-1] if verdict else '（沒有判定行，結束碼 %d）' % done.returncode,
           'verified_at': now(), 'environment': environment(), 'command': 'python3 -X utf8 ' + ' '.join(command),
           'bootstrap_sha256': hashlib.sha256((ROOT / 'bootstrap.py').read_bytes()).hexdigest()}
    if row['result'] == '通過' and not verdict:
        row['result'] = '未驗證'
    path = local_path()
    save(path, load(path) + [row])
    if row['result'] != '通過':
        raise Stop('發布前驗證沒通過（%s），不打標籤：%s' % (row['result'], row['verdict']))
    print('[release] %s 通過，記在本機：commit %s' % (row['version'], commit[:12]))
    return row


def reusable(commit):
    """同一個 commit 或同一份內容最近一次的受驗紀錄；最近一次不是通過就不沿用。"""
    tree = git('rev-parse', commit + '^{tree}')
    same = [r for r in load(local_path()) if r['verified_commit'] == commit or r['tree'] == tree]
    if same and same[-1]['result'] == '通過' and same[-1]['version'] == version():
        return same[-1]
    return None


def tagged_row(name):
    """既有標籤訊息裡的發布紀錄；跟標籤本身對不上就停。"""
    refuse = '本機已經有標籤 %s，%%s；同一個版本號不重發，先跳 VERSION' % name
    if git('cat-file', '-t', 'refs/tags/' + name) != 'tag':
        raise Stop(refuse % '但它不是 release.py 打的（沒有訊息）')
    try:
        row = json.loads(git('tag', '-l', '--format=%(contents:body)', name))
        stated = [row[key] for key in ('tag', 'version', 'result', 'tagged_commit', 'tree')]
    except (ValueError, KeyError, TypeError):
        raise Stop(refuse % '但訊息裡沒有完整的發布紀錄')
    commit = git('rev-parse', 'refs/tags/%s^{commit}' % name)
    if stated != [name, version(), '通過', commit, git('rev-parse', commit + '^{tree}')]:
        raise Stop(refuse % '但訊息裡的發布紀錄跟標籤指的內容對不上')
    return row


def recover(name, remote):
    """標籤已經在、`docs/releases.json` 沒有那一筆：從標籤補寫（改進建議 6）。"""
    row = tagged_row(name)
    if remote and remote.split()[0] != git('rev-parse', 'refs/tags/' + name):
        raise Stop('本機與 origin 的標籤 %s 不是同一個，不補寫；先查清楚哪一個是正式的' % name)
    path = ROOT / RELEASES
    rows = load(path)
    same = [r for r in rows if r.get('tag') == name]
    if same == [row]:
        raise Stop('本機已經有標籤 %s，發布紀錄也在；同一個版本號不重發，先跳 VERSION' % name)
    if same:
        raise Stop('%s 已有 %s 的紀錄，但跟標籤裡的不同；不覆寫，先查清楚' % (RELEASES, name))
    save(path, rows + [row])
    print('[release] 標籤 %s 先前已打好（%s），發布紀錄沒寫進去；已從標籤補寫 %s，要另外提交。' % (
        name, row['tagged_commit'][:12], RELEASES))
    print('標籤%s' % ('已經在 origin 上。' if remote else
                     '還沒推送；取得使用者同意後才跑：git push origin refs/tags/' + name))
    return 0


def tag():
    branch = git('rev-parse', '--abbrev-ref', 'HEAD')
    if branch != MAIN:
        raise Stop('只在 %s 上打正式標籤，現在在 %s' % (MAIN, branch))
    name = 'v' + version()
    local = git('tag', '--list', name)
    remote = git('ls-remote', '--tags', 'origin', 'refs/tags/' + name)
    if local:
        return recover(name, remote)      # 只寫紀錄檔、內容來自標籤，不要求工作樹乾淨
    clean()
    if remote:
        raise Stop('origin 已經有標籤 %s；同一個版本號不重發，先跳 VERSION。如果是發布紀錄沒寫進去，'
                   '先 git fetch origin tag %s 再重跑' % (name, name))
    reasons = deploy_records.missing(ROOT)
    if reasons:
        raise Stop('這份部署內容還不能發出去，不打標籤：%s。看現況：python3 -X utf8 tools/deploy_records.py' % '；'.join(reasons))
    commit = git('rev-parse', 'HEAD')
    found = reusable(commit)
    if found:
        print('[release] 沿用受驗紀錄：受驗 %s，標籤要指 %s（%s）' % (
            found['verified_commit'][:12], commit[:12],
            '同一個 commit' if found['verified_commit'] == commit else '內容相同'))
    else:
        print('[release] 標籤要指的 %s 沒有通過的受驗紀錄，現在驗證' % commit[:12])
        found = verify()
    row = dict(found, tag=name, tagged_commit=commit, scope=SCOPE, platforms=deploy_records.pair(ROOT))
    git('tag', '-a', name, commit, '-m', '%s\n\n%s' % (name, json.dumps(row, ensure_ascii=False, indent=1)))
    path = ROOT / RELEASES
    save(path, load(path) + [row])
    print('[release] 已在本機打標籤 %s → %s，還沒推送；發布紀錄在 %s，要另外提交。' % (name, commit[:12], RELEASES))
    print('推送標籤等於正式發布，取得使用者同意後才跑：git push origin refs/tags/' + name)
    return 0


def published(ver):
    """→ (這一版的發布紀錄, 不能沿用的理由)。"""
    rows = [r for r in load(ROOT / RELEASES) if r['version'] == ver]
    if not rows:
        return None, '沒有 v%s 的發布紀錄' % ver
    row = rows[-1]
    if row['result'] != '通過':
        return None, '發布紀錄不是通過'
    if row['bootstrap_sha256'] != hashlib.sha256((ROOT / 'bootstrap.py').read_bytes()).hexdigest():
        return None, '現在的 bootstrap.py 跟發布時不同'
    return row, None


def deployed_version(project):
    try:
        found = DEPLOYED.search((project / 'AGENTS.md').read_text(encoding='utf-8'))
    except OSError:
        return None
    return found.group(1) if found else None


def preview(project, gen):
    """更新預演：有哪些共用內容跟本版不同，或還在舊位置、等著搬。"""
    import sync_project
    plan = sync_project.sync(project, gen)
    return (list(plan.errors) + [rel for _, _, rel in plan.writes]
            + ['%s（要搬到新位置）' % old.relative_to(project).as_posix() for old, _, _ in plan.moves])


def own_check(project):
    """跑專案自己的 check_system.py（只讀）→ (通過與否, 最後一行或沒過的原因)。"""
    if not (project / CHECKER).is_file():
        return False, '沒有 ' + CHECKER
    done = subprocess.run([sys.executable, '-X', 'utf8', '-B', CHECKER], cwd=project,
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    last = (done.stdout.strip().splitlines() or done.stderr.strip().splitlines() or ['沒有輸出'])[-1]
    return not done.returncode, last if not done.returncode else '結束碼 %d，%s' % (done.returncode, last)


def look(project, row, gen):
    """→ (專案現在的版本, 待確認的原因清單)；空清單就是已確認。"""
    current, mine = version(), deployed_version(project)
    why = []
    if mine is None:
        why.append('讀不到專案的制度版本')
    elif mine != current:
        why.append('專案是 v%s，本 repo 是 v%s' % (mine, current))
    confirmed = row.get('confirmed') or {}
    if not confirmed:
        why.append('還沒確認過')
    elif confirmed.get('version') != current:
        why.append('上次確認的是 v%s' % confirmed.get('version'))
    if mine == current:
        changed = preview(project, gen)
        if changed:
            why.append('更新預演還有 %d 項要改：%s' % (len(changed), '、'.join(changed[:5])))
        passed, last = own_check(project)
        if not passed:
            why.append('專案自己的 check_system.py 沒通過：%s' % last)
    return mine, why


def confirm(project, row, gen):
    current, mine = version(), deployed_version(project)
    if mine != current:
        raise Stop('專案的制度版本是 %s，不是 v%s；先同步' % (mine and 'v' + mine, current))
    changed = preview(project, gen)
    if changed:
        raise Stop('更新預演還有東西要改，部署結果不等於這一版：%s' % '、'.join(changed))
    passed, last = own_check(project)
    if not passed:
        raise Stop('專案自己的 check_system.py 沒通過：%s' % last)
    shared, why = published(current)
    if shared:
        print('[共用部分] 沿用：來源 %s（受驗 %s）、取得時間 %s\n  適用範圍：%s\n  環境：%s' % (
            shared['tag'], shared['verified_commit'][:12], shared['verified_at'], shared['scope'],
            '、'.join('%s %s' % kv for kv in shared['environment'].items())))
        for one in shared.get('platforms', ()):
            print('  %s %s：%s（%s）' % (one['platform'], one['scope'], one['result'], one['verified_at']))
    else:
        print('[共用部分] 未驗證：%s，不能沿用' % why)
    print('[專案部分] 版本 v%s、更新預演 0 項、check_system.py：%s' % (mine, last))
    print('[專案差異] 這裡不查：照專案 HANDOFF.md 的驗證指令另外跑')
    row['confirmed'] = {'version': current, 'at': now(), 'commit': git('rev-parse', 'HEAD', cwd=project),
                        'check_system': last, 'shared': shared['tag'] if shared else '未驗證'}


def projects(path, target=None):
    import sync_project
    path = path.resolve()
    decisions = sync_project.inventory_decisions(path)
    rows = json.loads(path.read_text(encoding='utf-8'))
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='release-projects-'))
    try:
        sync_project.extract(tmp)
        if target is not None:
            hits = [i for i, (p, _) in enumerate(decisions) if p == target.resolve()]
            if not hits:
                raise Stop('清單裡沒有這個專案：%s' % target)
            project, reason = decisions[hits[0]]
            if reason:
                raise Stop('%s：%s' % (project, reason))
            confirm(project, rows[hits[0]], tmp)
            save(path, rows)
            print('[release] 已確認 %s' % project)
            return 0
        waiting = 0
        print('本 repo 是 v%s' % version())
        for (project, reason), row in zip(decisions, rows):
            if row['status'] == 'archived':
                print('已完結　%s' % project)
                continue
            mine, why = (None, [reason]) if reason else look(project, row, tmp)
            waiting += bool(why)
            print('%s　%s　%s%s' % ('待確認' if why else '已確認', project, 'v' + mine if mine else '版本不明',
                                  '：' + '；'.join(why) if why else '（%s）' % row['confirmed']['at']))
        print('待確認 %d 個' % waiting)
        return 1 if waiting else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('verify')
    sub.add_parser('tag')
    listing = sub.add_parser('projects')
    listing.add_argument('inventory', type=pathlib.Path)
    listing.add_argument('--confirm', type=pathlib.Path, metavar='專案路徑')
    args = parser.parse_args(argv)
    try:
        if args.command == 'verify':
            verify()
            return 0
        return tag() if args.command == 'tag' else projects(args.inventory, args.confirm)
    except (Stop, deploy_records.Stop, OSError, ValueError) as error:
        print('🔴 %s' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
