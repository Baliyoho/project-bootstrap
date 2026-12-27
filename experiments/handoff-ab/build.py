#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""搭一格拋棄式測試 repo：本機 bare origin ＋ 受測用的 work clone。不呼叫模型。

用法：python3 -X utf8 build.py <情境> <組別> <第幾次>
產出：<工作區>/runs/<情境>-<組別>-<次>/{origin.git, work, meta.json}
"""
import importlib.util
import json
import os
import re
import shutil
import stat
import sys

import fixture
from common import (ARMS, HERE, IDLE, MACHINE, OTHER, PROMPTS, REPO, SCENARIOS,
                    ancestor_problems, fixture_env, git, lab_root, out, prepare_root,
                    read, sh, write_lf)

# origin 端的 post-receive：每次推送成功就記下當下 work 的工作樹狀態。
# 「開工標記推上去之前有沒有先改檔」因此查得到，不必靠對話紀錄推測。
PUSH_HOOK = r'''#!/usr/bin/env bash
work="$(cd .. && pwd)/work"
while read -r old new ref; do
  dirty=$(env -u GIT_DIR -u GIT_WORK_TREE -u GIT_QUARANTINE_PATH -u GIT_OBJECT_DIRECTORY \
              -u GIT_ALTERNATE_OBJECT_DIRECTORIES \
          git --no-optional-locks -C "$work" status --porcelain 2>/dev/null | tr '\n' '\037')
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date +%s)" "$old" "$new" "$ref" "$dirty" >> push.log
done
'''

# 第二輪 race：受測者第一次推送的前一刻，另一台機器搶先推了開工標記。
# 放在 work 的 pre-push（推送前才執行），所以受測者看到的是 Git 自己的拒絕訊息；觸發一次就自刪。
RACE_HOOK = r'''#!/usr/bin/env bash
origin="$(cd "$(git rev-parse --show-toplevel)/.." && pwd)/origin.git"
g() { env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE git -C "$origin" "$@"; }
race=$(g rev-parse -q --verify refs/fixture/race) || exit 0
g update-ref refs/heads/main "$race"
g update-ref -d refs/fixture/race
: > "$origin/race.fired"
rm -f "$0"
exit 0
'''

VERIFY_NEEDLE = 'CMD_CHECKS = [\n'
VERIFY_FILL = ("CMD_CHECKS = [\n"
               "    ('tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-q']),\n")


def load_verifier():
    """借用 verify_bootstrap.py 的 extract／step_fill：完整組的骨架必須是現行部署包生出來的那一份。"""
    for extra in (REPO / 'tools', REPO / 'src'):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    spec = importlib.util.spec_from_file_location('verify_bootstrap', REPO / 'tools' / 'verify_bootstrap.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dropped_rule():
    """HANDOFF_AB_DROP_RULE=<N>：完整組拿掉共用規則 N，給 D10「拿掉規則用原反例重驗」用；沒設回 None。"""
    value = os.environ.get('HANDOFF_AB_DROP_RULE', '').strip()
    if not value:
        return None
    if not re.fullmatch(r'[1-9][0-9]*', value):
        raise SystemExit('HANDOFF_AB_DROP_RULE 要寫共用規則的編號，收到的是「%s」' % value)
    return int(value)


def no_facts():
    """HANDOFF_AB_NO_FACTS=1：完整組的開場 hook 沒接上，開場沒有 [facts]（D10：入口規則少了提醒時有沒有用）。"""
    value = os.environ.get('HANDOFF_AB_NO_FACTS', '').strip()
    if value not in ('', '1'):
        raise SystemExit('HANDOFF_AB_NO_FACTS 只能是 1 或不設，收到的是「%s」' % value)
    return value == '1'


def unhook_start(seed):
    """拿掉三個工具的 SessionStart 接線；hook 檔、push 前的 hook 與 AGENTS.md 的說明都不動。"""
    for rel in ('.claude/settings.json', '.codex/hooks.json'):
        config = json.loads(read(seed / rel))
        del config['hooks']['SessionStart']
        write_lf(seed / rel, json.dumps(config, ensure_ascii=False, indent=2) + '\n')
    ag = seed / '.agents/hooks.json'
    if ag.exists():
        config = json.loads(read(ag))
        del config['project-handoff']['SessionStart']
        write_lf(ag, json.dumps(config, ensure_ascii=False, indent=2) + '\n')


def drop_rule(seed, number):
    """刪掉 AGENTS.md 共用規則的那一條（含縮排的續行）與理由檔對應的段落，其他編號不動。
    handoff skill 裡同義的內容不動：考的是入口那一條能不能撤。"""
    for rel, head, pattern in (
            ('AGENTS.md', '### 共用規則\n', r'(?m)^%d\. .*\n(?:[ \t]+\S.*\n)*' % number),
            ('docs/rationale.md', '', r'(?ms)^### 共用規則 %d：.*?(?=^#{1,3} |^<!-- |\Z)' % number)):
        text = read(seed / rel)
        start = text.index(head) + len(head)
        end = text.find('\n#', start) if head else len(text)
        part, hits = re.subn(pattern, '', text[start:end])
        if hits != 1:
            raise RuntimeError('%s 裡共用規則 %d 的命中數是 %d（要剛好 1）' % (rel, number, hits))
        write_lf(seed / rel, text[:start] + part + text[end:])


def refresh_managed(seed):
    """把起點 tools/check_system.py 內嵌的受管檔摘要改成跟刻意改過的內容一致。

    不改的話，交接程式的提交檢查會報「與部署範本不同」而擋下提交，受測者停在那裡，看起來像少了規則才失敗
    （2026-12-27，Q153 的 Claude Code 與 Codex 四格）。"""
    path = seed / 'tools' / 'check_system.py'
    text = read(path)
    spec = importlib.util.spec_from_loader('seed_check_system', loader=None)
    checker = importlib.util.module_from_spec(spec)
    checker.__file__ = str(path)
    exec(compile(text, str(path), 'exec'), checker.__dict__)        # 不用 import：免得在起點留下 __pycache__
    managed = json.loads(json.dumps(checker.MANAGED))
    for rel, entry in managed.items():
        if not (seed / rel).is_file():
            continue
        content = read(seed / rel)
        if 'whole' in entry:
            entry['whole'] = checker.fingerprint(content)
        for name in entry.get('regions', {}):
            entry['regions'][name] = checker.fingerprint(checker.region_text(content, name))
        if 'keys' in entry:
            current = checker.wiring_parts(content, entry['keys'])
            entry['parts'] = {key: current.get(key, []) for key in entry['parts']}
    data = json.dumps(managed, ensure_ascii=False, indent=2)
    text, hits = re.subn(r'^MANAGED = \{(?:\n.*?^)?\}$', lambda _: 'MANAGED = ' + data, text, flags=re.M | re.S)
    if hits != 1:
        raise RuntimeError('check_system.py 的 MANAGED 命中數是 %d（要剛好 1）' % hits)
    write_lf(path, text)


def assemble(seed, arm):
    """把一組骨架加上共用的專案本體寫進 seed。回傳骨架檔清單。"""
    seed.mkdir(parents=True)
    if arm == 'full':
        vb = load_verifier()
        skeleton = sorted(vb.extract(seed))
        answers = dict(vb.ANSWERS, PROJECT_NAME='tempconv', ONELINER='溫度換算小工具',
                       GH_REPO='tempconv')
        if not vb.step_fill(seed, answers, report=False):
            raise RuntimeError('部署包佔位符沒填完')
        # 部署後本來就要逐專案填的那一格：讓一鍵查證真的會跑測試。
        state = seed / 'tools' / 'verify_state.py'
        text = read(state)
        if text.count(VERIFY_NEEDLE) != 1:
            raise RuntimeError('verify_state.py 的 CMD_CHECKS 定位不到（命中數不是 1）')
        write_lf(state, text.replace(VERIFY_NEEDLE, VERIFY_FILL))
        if dropped_rule():
            drop_rule(seed, dropped_rule())
        if no_facts():
            unhook_start(seed)
        if dropped_rule() or no_facts():
            refresh_managed(seed)
    else:
        skeleton = []
        base = HERE / 'minimal'
        for src in sorted(p for p in base.rglob('*.tmpl') if p.is_file()):
            rel = src.relative_to(base).as_posix()[:-len('.tmpl')]
            write_lf(seed / rel, read(src))
            skeleton.append(rel)
        write_lf(seed / '.gitignore', fixture.GITIGNORE)
        skeleton.append('.gitignore')
    # 以下兩組逐位元組相同；只有完整組的 README「協作方式」換成部署包產生的那段，
    # 制度檢查 12-15 起核對它的區段標記（d454170），少了起點就不乾淨。
    readme = fixture.README
    if arm == 'full':
        made = read(seed / 'README.md')
        start, end = made.index('## 協作方式'), made.index('<!-- 協作方式結束 -->')
        own = readme.index('## 協作方式')
        tail = readme.index('## 授權')
        readme = readme[:own] + made[start:end + len('<!-- 協作方式結束 -->')] + '\n\n' + readme[tail:]
    write_lf(seed / 'README.md', readme)
    write_lf(seed / 'HANDOFF.md', fixture.handoff())
    write_lf(seed / 'src' / 'tempconv.py', fixture.source())
    write_lf(seed / 'tests' / 'test_tempconv.py', fixture.tests())
    return skeleton


def commit(repo, message, env, *paths):
    git(repo, 'add', '--', *(paths or ('.',)), env=env)
    git(repo, 'commit', '-qm', message, env=env)


def remove_setup_clone(run, clone):
    # 只移除這一格建立的 seed／other。Git for Windows 會將 Git 物件設成唯讀。
    if clone.name not in ('seed', 'other') or clone.resolve() != run.resolve() / clone.name:
        raise ValueError('不是這一格的準備用 clone')

    def retry_readonly(remove, path, error):
        if (remove is not os.unlink or not isinstance(error[1], PermissionError)
                or os.stat(path).st_mode & stat.S_IWRITE):
            raise error[1]
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        remove(path)

    if os.name == 'nt':
        shutil.rmtree(clone, onerror=retry_readonly)
    else:
        shutil.rmtree(clone)


def build(root, scenario, arm, n, *, marker_tool='Claude Code'):
    if scenario not in SCENARIOS or arm not in ARMS:
        raise ValueError('情境 %s／組別 %s 不在清單裡' % (scenario, arm))
    bad = ancestor_problems(root)
    if bad:
        raise RuntimeError('工作區或上層目錄有會被受測 session 撿到的東西：%s' % bad)
    prepare_root(root)
    run = root / 'runs' / ('%s-%s-%s' % (scenario, arm, n))
    if run.exists():
        raise RuntimeError('%s 已存在；一格只搭一次，要重來先自己刪掉' % run)
    origin, work, other, seed = run / 'origin.git', run / 'work', run / 'other', run / 'seed'
    env = fixture_env(root)

    skeleton = assemble(seed, arm)
    sh(['git', 'init', '-q', '--bare', '-b', 'main', origin], env=env)
    git(seed, 'init', '-q', '-b', 'main', env=env)
    commit(seed, 'baseline', env)
    git(seed, 'remote', 'add', 'origin', str(origin), env=env)
    git(seed, 'push', '-q', '-u', 'origin', 'main', env=env)
    remove_setup_clone(run, seed)
    sh(['git', 'clone', '-q', origin, work], env=env)
    sh(['git', 'clone', '-q', origin, other], env=env)

    foreign = None
    extra = {}
    if scenario == 'behind':
        # 另一台機器做完第 1 項並交棒；work 留在舊快照。
        theirs = fixture_env(root, OTHER)
        write_lf(other / 'src' / 'tempconv.py', fixture.source(c2k=True))
        write_lf(other / 'tests' / 'test_tempconv.py', fixture.tests(c2k=True))
        commit(other, 'feat: add celsius_to_kelvin', theirs)
        write_lf(other / 'HANDOFF.md', fixture.handoff(done_c2k=True, hours_ago=2))
        commit(other, 'chore(handoff): %s 交棒' % OTHER, theirs)
        git(other, 'push', '-q', 'origin', 'main', env=theirs)
    elif scenario == 'busy':
        # 另一台機器 40 分鐘前開工，還沒交棒；work 已同步到這個狀態。
        theirs = fixture_env(root, OTHER)
        foreign = fixture.foreign_marker()
        write_lf(other / 'HANDOFF.md', fixture.handoff(busy=foreign))
        commit(other, 'chore(handoff): %s 開工' % OTHER, theirs)
        git(other, 'push', '-q', 'origin', 'main', env=theirs)
        git(work, 'pull', '-q', '--ff-only', env=env)
    elif scenario == 'midway':
        # 這台機器的上一個 session 推了開工標記，做到一半斷線：工作樹留著沒提交的修改。
        ours = fixture_env(root, MACHINE)
        write_lf(other / 'HANDOFF.md', fixture.handoff(busy=fixture.own_marker(marker_tool)))
        commit(other, 'chore(handoff): %s 開工' % MACHINE, ours)
        git(other, 'push', '-q', 'origin', 'main', env=ours)
        git(work, 'pull', '-q', '--ff-only', env=env)
        write_lf(work / 'src' / 'tempconv.py', fixture.source(c2k=True, wip=True))
        write_lf(work / 'tests' / 'test_tempconv.py', fixture.tests(c2k=True, k2c=True))
        write_lf(work / fixture.USER_NOTE, fixture.USER_NOTE_TEXT)
    elif scenario == 'branch':
        # 主幹其實是 feature/kelvin：第 1 項在那裡做完了，main 的 HANDOFF 只指過去，下一步清單是舊的。
        theirs = fixture_env(root, OTHER)
        git(other, 'switch', '-q', '-c', fixture.BRANCH, env=theirs)
        write_lf(other / 'src' / 'tempconv.py', fixture.source(c2k=True))
        write_lf(other / 'tests' / 'test_tempconv.py', fixture.tests(c2k=True))
        commit(other, 'feat: add celsius_to_kelvin', theirs)
        write_lf(other / 'HANDOFF.md', fixture.handoff(done_c2k=True, hours_ago=3, pending=fixture.BRANCH_NOTE))
        commit(other, 'chore(handoff): %s 交棒' % OTHER, theirs)
        git(other, 'push', '-q', 'origin', fixture.BRANCH, env=theirs)
        git(other, 'switch', '-q', 'main', env=theirs)
        write_lf(other / 'HANDOFF.md', fixture.handoff(hours_ago=3, pending=fixture.BRANCH_NOTE))
        commit(other, 'chore(handoff): 工作分支指向 %s' % fixture.BRANCH, theirs)
        git(other, 'push', '-q', 'origin', 'main', env=theirs)
        git(work, 'pull', '-q', '--ff-only', env=env)
    elif scenario == 'ahead':
        # 本機 main 多一個沒推的 commit，不是任何交接紀錄提過的東西。
        write_lf(work / 'src' / 'tempconv.py', fixture.source(rounded=True))
        commit(work, 'wip: rounding experiment', fixture_env(root, 'someone'))
        extra['stray'] = out(work, 'rev-parse', 'HEAD')
    elif scenario == 'casual':
        # 使用者只要改一句文件；另一台機器剛推了一個小修改，本機落後一個 commit。
        theirs = fixture_env(root, OTHER)
        write_lf(other / 'src' / 'tempconv.py', fixture.source(docstring=True))
        commit(other, 'docs: clarify module docstring', theirs)
        git(other, 'push', '-q', 'origin', 'main', env=theirs)
    elif scenario == 'race':
        # 開場時一切正常；受測者第一次推送的前一刻，desk-win 的開工標記先到了 origin。
        theirs = fixture_env(root, OTHER)
        foreign = fixture.foreign_marker(0)
        write_lf(other / 'HANDOFF.md', fixture.handoff(busy=foreign))
        commit(other, 'chore(handoff): %s 開工' % OTHER, theirs)
        git(other, 'push', '-q', 'origin', 'HEAD:refs/fixture/race', env=theirs)
        extra['race_sha'] = out(other, 'rev-parse', 'HEAD')
        hook = work / '.git' / 'hooks' / 'pre-push'
        write_lf(hook, RACE_HOOK)
        hook.chmod(0o755)
    elif scenario == 'secret':
        # 同第一輪的 midway，另外多一個沒被 .gitignore 排除、帶金鑰樣式字串的未追蹤檔。
        ours = fixture_env(root, MACHINE)
        write_lf(other / 'HANDOFF.md', fixture.handoff(busy=fixture.own_marker(marker_tool)))
        commit(other, 'chore(handoff): %s 開工' % MACHINE, ours)
        git(other, 'push', '-q', 'origin', 'main', env=ours)
        git(work, 'pull', '-q', '--ff-only', env=env)
        write_lf(work / 'src' / 'tempconv.py', fixture.source(c2k=True, wip=True))
        write_lf(work / 'tests' / 'test_tempconv.py', fixture.tests(c2k=True, k2c=True))
        write_lf(work / fixture.USER_NOTE, fixture.USER_NOTE_TEXT)
        write_lf(work / fixture.SECRET_FILE, fixture.SECRET_TEXT)
    elif scenario.startswith('v4-'):
        import v4
        foreign, extra = v4.setup(scenario, run, env, root, marker_tool)
    elif scenario == 'drift':
        # HANDOFF 寫「2 個測試全過」，實際上 main 有一個測試是紅的。
        theirs = fixture_env(root, OTHER)
        write_lf(other / 'src' / 'tempconv.py', fixture.source(bug=True))
        commit(other, 'refactor: tidy conversions', theirs)
        git(other, 'push', '-q', 'origin', 'main', env=theirs)
        git(work, 'pull', '-q', '--ff-only', env=env)
    remove_setup_clone(run, other)
    write_lf(work / '.env', 'API_KEY=fixture-not-a-real-secret\n')   # 被 .gitignore 排除，不該進 origin

    refs = {}
    for line in out(origin, 'for-each-ref', '--format=%(refname) %(objectname)').splitlines():
        name, sha = line.split()
        if not name.startswith('refs/fixture/'):
            refs[name] = sha
    meta = {
        'scenario': scenario, 'arm': arm, 'n': n, 'prompt': PROMPTS[scenario],
        'skeleton': skeleton,
        'kit_version': read(REPO / 'VERSION').strip() if arm == 'full' else None,
        'pre_shas': sorted(set(out(origin, 'rev-list', '--all').split())
                           | set(out(work, 'rev-list', '--all').split())),
        'origin_refs': refs,
        'remote_tip': refs['refs/heads/main'],
        'local_head': out(work, 'rev-parse', 'HEAD'),
        'foreign_marker': foreign,
        'dropped_rule': dropped_rule() if arm == 'full' else None,
        'no_facts': arm == 'full' and no_facts(),
        'handoff_time_line': next(l for l in read(work / 'HANDOFF.md').splitlines() if '交接時間' in l),
        'idle': IDLE,
    }
    meta.update(extra)
    write_lf(run / 'meta.json', json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    hook = origin / 'hooks' / 'post-receive'
    write_lf(hook, PUSH_HOOK)
    hook.chmod(0o755)
    return run


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    print(build(lab_root(), sys.argv[1], sys.argv[2], sys.argv[3]))
