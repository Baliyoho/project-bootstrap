"""tools/sync_project.py 的檢查：同步清單、範圍、權限、合併與自我保護。"""
import json
import os
import shutil
import sys
import types
from unittest.mock import patch

from verification.common import (
    EXPECTED, git, read_lf, record, ROOT, run, SHARED_END, SHARED_START, SKILL_DIR, SKILL_FILES, tool_env,
    write_lf,
)
from verification.deployed import step_fill


def ungated_cli():
    """真的 sync_project.py CLI，只跳過部署內容的驗證紀錄核對：開發途中的內容還沒有紀錄，而這裡要驗的是寫入沙箱專案的
    行為。紀錄核對本身由 tests/test_deploy_records_repo.py 用真的 CLI 驗。"""
    code = ('import sys; sys.path.insert(0, %r); import sync_project; sync_project.deploy_gate = list; '
            'sys.exit(sync_project.main())' % str(ROOT / 'tools'))
    return [sys.executable, '-X', 'utf8', '-c', code]


def step_sync_self_guard():
    """`sync_project.py <本 repo 路徑>` 必須拒絕，而且預演輸出裡一個 `UPDATE` 都沒有。

    本 repo 的兩份接線跟 `WIRING` 清單同名、指的卻是自己的 hook；被同步一次就改成指向
    不存在的 `git-freshness.sh`，開場檢查靜默失效（2026-11-01 實測手打路徑會印出兩個 `UPDATE`）。
    只查有印出拒絕不夠：「印了話卻照樣改檔」的版本也會過。
    """
    out = run([sys.executable, '-X', 'utf8', 'tools/sync_project.py', str(ROOT)],
              cwd=ROOT).stdout
    refused, untouched = '不是同步目標' in out, 'UPDATE' not in out
    if not (refused and untouched):
        record('FAIL', 'sync 拒絕本 repo',
               '%s%s' % ('' if refused else '沒印出拒絕；',
                         '' if untouched else '預演仍要改檔（UPDATE）')
               + chr(10) + '           輸出：' + out.strip()[:200])
        return False
    record('OK', 'sync 拒絕本 repo', '手打本 repo 路徑→拒絕，預演零 UPDATE')
    return True


def fixture_origin(project, claim=False):
    """本機 bare remote，讓同步測試遵守真實 A1／A5 前提。"""
    def must(args):
        r = git(args, project)
        if r.returncode:
            raise RuntimeError('fixture origin: ' + r.stderr)
    remote = project.parent / (project.name + '-origin.git')
    must(['init', '--bare', '-q', str(remote)])
    must(['remote', 'add', 'origin', str(remote)])
    must(['push', '-qu', 'origin', 'HEAD'])
    owner = '`fixture-machine` ／ `Codex CLI` ／ `fixture-session`，2026-11-03 開工'
    if claim:
        write_lf(project / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
        must(['add', 'HANDOFF.md'])
        must(['commit', '-qm', 'A5 claim'])
        must(['push', '-q', 'origin', 'HEAD'])
    return owner


def wiring_preservation_problems(sp):
    """R01／R02：保存內容與觸發條件，不能只靠成功退出推定。"""
    own = {'type': 'command', 'command': 'bash .bootstrap/hooks/pre-push-handoff.sh'}
    auth_group = {'matcher': 'Bash|PowerShell', 'hooks': [dict(own, timeout=30)]}
    auth = json.dumps({'hooks': {'PreToolUse': [auth_group]}})
    bad = []
    commands = [
        'python audit_hook.py --watch git-freshness.sh',
        'echo pre-push-handoff.sh',
        'bash project/pre-push-handoff.sh',
        own['command'] + ' && echo project-audit',
    ]
    for field in ('command', 'commandWindows'):
        for command in commands:
            custom = {'type': 'command', field: command}
            group = dict(auth_group, hooks=[own, custom])
            cur = json.dumps({'hooks': {'PreToolUse': [group]}})
            new, _, err = sp.merge_wiring(auth, cur)
            if not err or new is not None or sp.handler_scripts(custom):
                bad.append('R01 未拒絕不明命令：' + field + ' ' + command)
    # 任一命令欄不明，就不能認領整個雙平台 handler。
    mixed = dict(own, commandWindows='echo pre-push-handoff.sh')
    if sp.handler_scripts(mixed):
        bad.append('R01 雙平台命令只認得一欄仍被認領')
    for matcher in (None, '', '*', 'Bash', 'Bash|PowerShell'):
        group = {'hooks': [own, {'type': 'command', 'command': 'echo all-tools-audit'}]}
        if matcher is not None:
            group['matcher'] = matcher
        cur = json.dumps({'hooks': {'PreToolUse': [group]}})
        new, _, err = sp.merge_wiring(auth, cur)
        if matcher != 'Bash|PowerShell':
            if not err or new is not None:
                bad.append('R02 matcher 語意被改：' + repr(matcher))
        elif err or not new or json.loads(new)['hooks']['PreToolUse'][0]['hooks'][-1] != group['hooks'][-1]:
            bad.append('R02 一致 matcher 的自訂 handler 沒保留')
    for side in ('current', 'authority'):
        cur_group = dict(auth_group, hooks=[own, {'type': 'command', 'command': 'echo custom'}])
        ag = dict(auth_group)
        (cur_group if side == 'current' else ag)['extra-setting'] = True
        if not sp.merge_wiring(json.dumps({'hooks': {'PreToolUse': [ag]}}),
                               json.dumps({'hooks': {'PreToolUse': [cur_group]}}))[2]:
            bad.append('R02 組層欄位變動未拒絕：' + side)
    return bad


def step_sync_safety(tmp):
    """同步器的資料保全與失敗訊號（查核報告 F02／F03）。

    F02：骨架擁有的是指向骨架腳本的 handler，不是整組；專案加在同一組的 hook 要保留。
    F03：先算完、驗完才寫；任一檔算不出來就零寫入，任何目標沒完成就非零退出。
    """
    import sync_project as sp
    bad = wiring_preservation_problems(sp)
    # 負向測試恢復兩種舊判準；同一套行為斷言必須能抓到缺口。
    import types
    source = read_lf(ROOT / 'tools/sync_project.py')
    start = source.index('def handler_scripts(')
    end = source.index('\n\ndef scripts_in(', start)
    old_handler = '''def handler_scripts(handler):
    cmd = '%s %s' % (handler.get('command', ''), handler.get('commandWindows', ''))
    return frozenset(s for s in OWNED_SCRIPTS if s in cmd)
'''
    mutants = [source[:start] + old_handler + source[end:],
               source.replace('if meta_now.get(k) != meta_auth.get(k)',
                              'if k in meta_now and k in meta_auth and meta_now[k] != meta_auth[k]')]
    for i, text in enumerate(mutants):
        mutant = types.ModuleType('sync_mutant')
        mutant.__file__ = str(ROOT / 'tools/sync_project.py')
        exec(compile(text, mutant.__file__, 'exec'), mutant.__dict__)
        if not wiring_preservation_problems(mutant):
            bad.append('R01／R02 負向測試沒抓到舊判準 ' + str(i))

    def J(o):
        return json.dumps(o, ensure_ascii=False, indent=2)

    own = {'type': 'command', 'command': 'bash .bootstrap/hooks/pre-push-handoff.sh'}
    mine = {'type': 'command', 'command': 'echo project-own'}
    auth = J({'hooks': {'PreToolUse': [{'matcher': 'Bash|PowerShell',
                                        'hooks': [dict(own, timeout=30)]}]}})

    # ① 同一組裡有專案自己的 handler，而骨架 handler 要更新 → 兩者都要在
    cur = J({'hooks': {'PreToolUse': [{'matcher': 'Bash|PowerShell',
                                       'hooks': [dict(own, timeout=10), mine]}]}})
    new, _, err = sp.merge_wiring(auth, cur)
    if err or new is None:
        bad.append('同組自訂 hook：%s' % (err or '沒認出骨架 handler 要更新'))
    else:
        hs = json.loads(new)['hooks']['PreToolUse'][0]['hooks']
        if not any(h.get('command') == 'echo project-own' for h in hs):
            bad.append('同組自訂 hook 被刪掉了（F02 的原始缺陷）')
        if not any(h.get('timeout') == 30 for h in hs):
            bad.append('同組的骨架 handler 沒更新成權威版')

    # ② 同一組裡有專案 handler，而權威版要改這一組的 matcher → 拒絕並說出新舊值，
    #    不要靜默把專案那個 handler 的觸發條件一起換掉
    stale = J({'hooks': {'PreToolUse': [{'matcher': 'Bash',
                                         'hooks': [dict(own, timeout=30), mine]}]}})
    new, _, err = sp.merge_wiring(auth, stale)
    if not err or new is not None:
        bad.append('matcher 衝突沒被拒絕——專案 handler 的觸發條件會被悄悄換掉')
    elif 'Bash|PowerShell' not in err or 'matcher' not in err:
        bad.append('matcher 衝突的訊息沒說出要改什麼（看不出該怎麼手動處理）')

    # ③ 專案有兩組都指向同一支骨架腳本 → 不敢猜要更新哪一組
    dup = J({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [own]},
                                      {'matcher': 'Bash', 'hooks': [own]}]}})
    if sp.merge_wiring(auth, dup)[2] is None:
        bad.append('重複的骨架組沒被拒絕')

    # ④ 分組方式跟權威版不同（兩支腳本擠在一組）→ 拒絕，不要在後面另外補一組，
    #    否則同一支腳本掛兩次：開場印兩遍、防呆跑兩次
    other = {'type': 'command', 'command': 'bash .bootstrap/hooks/git-freshness.sh'}
    lumped = J({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [own, other]}]}})
    merged, _, err = sp.merge_wiring(auth, lumped)
    if err is None:
        hs = json.loads(merged)['hooks']['PreToolUse'] if merged else []
        n = sum('pre-push-handoff.sh' in h.get('command', '')
                for g in hs for h in g.get('hooks', []))
        bad.append('分組方式不同卻照樣合併了（骨架腳本出現 %d 次）' % n)

    # ⑤ 只有 commandWindows 的 handler 也要算成骨架的（Codex 的 Windows 接線就是這形狀）
    if 'pre-push-handoff.sh' not in sp.handler_scripts(
            {'type': 'command', 'commandWindows':
             'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\').bootstrap\\hooks\\codex-hook.cmd" pre-push-handoff.sh; exit $LASTEXITCODE'}):
        bad.append('只有 commandWindows 的 handler 沒被認成骨架的')

    # ⑥ HANDOFF 舊節名「## 已完成」改名「## 目前進度」：註記保留、內文不動、新名不動
    for before, after in (
        ('## 已完成\n\n- 已完成的事\n', '## 目前進度\n\n- 已完成的事\n'),
        ('## 已完成（2026-11-01）\n- x\n', '## 目前進度（2026-11-01）\n- x\n'),
        ('## 目前進度\n\n- 已完成\n', None),
    ):
        if sp.ensure_progress_heading(before) != after:
            bad.append('「## 已完成」改名結果不對：%r' % before[:24])

    # ⑦ v4 交接欄位（2026-12-08 期 1 B-3）：舊欄位名改名、補「驗證指令」與「## repo 外成果」，內容不動
    old = ('## Git 狀態\n\n- Repo：`o/r`；權威分支：`main`。\n- **待續分支**：無。\n- **工作中**：無（已交棒）\n\n'
           '## 地雷與注意事項\n\n- 無。\n\n## 服務查證與期望快照\n\n`python3 tools/verify_state.py --strict`\nok=1\n\n'
           '## 懸置事項（AI 勿自行處理）\n\n- 無。\n')
    got, notes = sp.ensure_handoff_v4(old)
    want = ('## Git 狀態\n\n- Repo：`o/r`；預設分支：`main`。\n- **工作分支**：無。\n- **工作中**：無（已交棒）\n\n'
            '## 地雷與注意事項\n\n- 無。\n\n' + '\n'.join(sp.OUTSIDE_SECTION) + '\n## 專案驗證與期望快照\n\n'
            '- **驗證指令**：`python3 tools/verify_state.py --strict`\n`python3 tools/verify_state.py --strict`\nok=1\n\n'
            '## 懸置事項（AI 勿自行處理）\n\n- 無。\n')
    if got != want or len(notes) != 5:
        bad.append('v4 交接欄位遷移結果不對（%d 則註記）' % len(notes))
    if sp.ensure_handoff_v4(want) != (None, []):
        bad.append('已是 v4 欄位的交接文件又被改了')
    bare, _ = sp.ensure_handoff_v4('## 專案驗證與期望快照\n\n<輸出>\n')
    if sp.VERIFY_FIELD % sp.DEFAULT_VERIFY not in (bare or ''):
        bad.append('那一節沒有指令時沒補上預設的驗證指令')

    # ── F03：拿一個最小假專案跑真的 CLI
    proj = tmp / 'sync-safety' / 'proj'
    (proj / '.claude' / 'skills' / 'handoff').mkdir(parents=True)
    skill = proj / '.claude' / 'skills' / 'handoff' / 'SKILL.md'
    write_lf(skill, 'stale skill')
    wiring = proj / '.claude' / 'settings.json'
    write_lf(wiring, '{ not json')
    write_lf(proj / 'HANDOFF.md', sp.BUSY_FIELD + '\n')
    for args in (['init', '-q', '-b', 'main'], ['add', '.'], ['commit', '-qm', 'fixture']):
        if git(args, proj).returncode:
            raise RuntimeError('同步安全 Git fixture 建立失敗')
    owner = fixture_origin(proj, claim=True)

    def cli(*args):
        extra = ['--owner', owner] if str(proj) in args else []
        return run(ungated_cli() + list(args) + extra, cwd=ROOT)

    for group in (
        {'matcher': 'Bash|PowerShell', 'hooks': [own, {'type': 'command',
          'command': 'python audit_hook.py --watch git-freshness.sh'}]},
        {'hooks': [own, mine]},
    ):
        text = J({'hooks': {'PreToolUse': [group]}})
        write_lf(wiring, text)
        r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
        if r.returncode == 0 or read_lf(wiring) != text or read_lf(skill) != 'stale skill':
            bad.append('R01／R02 CLI 未拒絕或未維持零寫入')
    write_lf(wiring, '{ not json')

    r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
    if r.returncode == 0:
        bad.append('壞 JSON 的目標竟然 exit 0（F03 的原始缺陷）')
    if skill.read_text(encoding='utf-8') != 'stale skill':
        bad.append('算不出來卻已經寫了別的檔——preflight 沒有擋住部分寫入')
    if '都已經是 v' in r.stdout:
        bad.append('失敗卻宣稱「全部都已經是最新版」')

    r = cli(str(tmp / 'sync-safety' / 'absent'))
    if r.returncode == 0 or '都已經是 v' in r.stdout:
        bad.append('不存在的目標竟然 exit 0 或宣稱最新版')

    # 修好之後要真的寫得進去、而且 exit 0——修法不能嚴到什麼都不敢改
    write_lf(wiring, '{"hooks":{}}')
    r = cli(str(proj), '--write', '--allow-dirty', '--accept-drift', '.claude/skills/handoff/SKILL.md')
    if r.returncode != 0 or skill.read_text(encoding='utf-8') == 'stale skill':
        bad.append('正常的目標沒同步成功（exit %d）' % r.returncode)
    r = cli(str(proj), '--allow-dirty')
    # 這個沙箱專案只放了幾個檔：要說「專案裡有的檔」而不是「全部」，缺的講出個數（2026-12-14）。
    if r.returncode != 0 or '專案裡有的檔都已經是 v' not in r.stdout or '個檔專案裡沒有，沒更新也沒比對' not in r.stdout:
        bad.append('重跑沒有回到「專案裡有的檔都已經是最新版」且 exit 0，或沒講出缺檔')

    if bad:
        record('FAIL', '同步安全', '；'.join(bad))
        return False
    record('OK', '同步安全',
           'handler 層所有權：同組自訂 hook 保留、matcher 衝突與重複／異常分組拒絕、'
           'commandWindows 認得出來；R01／R02 命令所有權與缺省 matcher 組合、兩個負向變異通過；HANDOFF「## 已完成」改名「## 目前進度」；'
           'preflight：壞 JSON 零寫入、失敗非零退出、修好後照樣同步得動')
    return True


def coverage_gaps(declared, expected=None):
    """同步清單對骨架：回傳 (範本有、清單沒歸類的, 清單有、範本沒有的)。"""
    expected = EXPECTED if expected is None else expected
    return expected - declared, declared - expected


def step_sync_coverage(dest):
    """同步清單要涵蓋骨架每一個檔，而且 hook 接線真的會被修好。

    兩份接線是 JSON、放不了 `source:` 標記，曾經不在同步清單裡，matcher 的修正就一直沒發下去、
    沒有徵兆（2026-10-30 查出）。新增範本忘了歸類要 FAIL；接線合併要換掉舊值、保住專案設定。
    """
    sys.path.insert(0, str(ROOT / 'tools'))
    import sync_project as sp

    declared = (set(sp.WHOLE) | {sp.SURGICAL} | set(sp.WIRING)
                | set(sp.PARTIAL) | set(sp.INSTANCE) | set(sp.REGIONS))
    missing, extra = coverage_gaps(declared)
    # 反例：清單少歸類一個範本、多一個不存在的，都要被看出來（F29：清單完整時這項本來沒有東西可抓）。
    sample = sorted(EXPECTED)[0]
    probe_bad = coverage_gaps(declared - {sample})[0] != {sample} or \
        coverage_gaps(declared | {'probe-extra.md'})[1] != {'probe-extra.md'}
    if missing or extra or probe_bad:
        bits = ['反例沒被抓到：少歸類或多列的範本沒被報出來'] if probe_bad else []
        if missing:
            bits.append('範本有、清單沒歸類：%s（這些檔沒人同步，而且不會有徵兆）'
                        % sorted(missing))
        if extra:
            bits.append('清單有、範本沒有：%s' % sorted(extra))
        record('FAIL', '同步清單涵蓋骨架', '；'.join(bits))
        return False
    record('OK', '同步清單涵蓋骨架',
           '%d 個範本全部歸類（整份覆蓋 %d／手術 1／接線 %d＋AG 1／補欄位 %d／產生的區段 %d／專案實例 %d）'
           % (len(EXPECTED), len(sp.WHOLE), len(sp.WIRING), len(sp.PARTIAL),
              len(sp.REGIONS), len(sp.INSTANCE)))

    # 接線合併：拿真的範本當權威，餵一份「舊 matcher ＋ 專案自己加的東西」進去。
    auth = (dest / '.claude' / 'settings.json').read_text(encoding='utf-8')
    stale = json.loads(auth)
    stale['hooks']['PreToolUse'][0]['matcher'] = 'Bash'          # 2026-09-13 之前的舊值
    auth_deny = stale.get('permissions', {}).get('deny', [])
    stale['permissions'] = {'allow': ['Bash(git status)'],       # 專案自己加的
                            'deny': ['Bash(rm -rf build)'] + auth_deny[1:]}   # 專案自己的禁止，範本少一條
    stale['hooks']['SessionStart'].append(                       # 專案自己加的 hook
        {'hooks': [{'type': 'command', 'command': 'bash .claude/hooks/project-own.sh'}]})
    new, _, err = sp.merge_wiring(auth, json.dumps(stale, ensure_ascii=False, indent=2))
    if err or new is None:
        record('FAIL', '接線合併', err or '舊 matcher 沒被認出來——落後的專案不會被修好')
        return False
    got = json.loads(new)
    start = [h for g in got['hooks']['SessionStart'] for h in g.get('hooks', [])]
    checks = {
        '換掉舊 matcher': got['hooks']['PreToolUse'][0].get('matcher') == 'Bash|PowerShell',
        '保留專案的 allow': got.get('permissions', {}).get('allow') == ['Bash(git status)'],
        '保留專案自己的禁止規則': 'Bash(rm -rf build)' in got.get('permissions', {}).get('deny', []),
        '補回範本的禁止規則': bool(auth_deny) and all(r in got.get('permissions', {}).get('deny', []) for r in auth_deny),
        '保留專案自己的 hook': any('project-own.sh' in h.get('command', '') for h in start),
        '骨架 hook 不重複': sum('git-freshness.sh' in h.get('command', '')
                             for h in start) == 1,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        record('FAIL', '接線合併', '沒做到：%s' % '、'.join(bad))
        return False
    # 已經一致就不該回報要改，否則每次同步都製造假變更，雜訊會讓人不再看輸出。
    same, _, err2 = sp.merge_wiring(auth, auth)
    if err2 or same is not None:
        record('FAIL', '接線合併', '內容已一致卻說要改（%s）' % (err2 or '會製造假變更'))
        return False
    # 專案的 permissions 格式壞掉時不猜，整份不動。
    broken = json.loads(auth)
    broken['permissions'] = {'deny': 'Bash(git stash)'}
    if sp.merge_wiring(auth, json.dumps(broken))[2] is None:
        record('FAIL', '接線合併', 'permissions.deny 不是陣列時沒有拒絕')
        return False
    record('OK', '接線合併', '舊 matcher 換新、專案的 allow 與自己的禁止規則保留、範本的禁止規則（%d 條）缺的補回、'
           'permissions 格式不對時拒絕、專案自有 hook 保留、已一致不動' % len(auth_deny))
    return True


def sync_owner_cli_problems(cli, folder, gen, scenarios=None):
    """R03：真 local bare origin；成功流程與拒絕情境都檢查檔案內容。"""
    bad = []
    for scenario in (scenarios or ('own', 'other', 'ahead', 'behind', 'diverged', 'offline', 'no-upstream', 'local-marker')):
        work = folder / ('owner-' + scenario)
        shutil.copytree(gen, work, ignore=shutil.ignore_patterns('.git'))
        step_fill(work, report=False)
        wiring = work / '.codex/hooks.json'
        write_lf(wiring, '{"hooks":{}}\n')
        def must(args, cwd=work):
            r = git(args, cwd)
            if r.returncode:
                raise RuntimeError('owner fixture: ' + r.stderr)
            return r
        must(['init', '-q', '-b', 'main'])
        must(['add', '.'])
        must(['commit', '-qm', 'fixture'])
        owner = fixture_origin(work)
        handoff = work / 'HANDOFF.md'
        text = read_lf(handoff).replace('無（已交棒）', owner)
        write_lf(handoff, text)
        must(['commit', '-qam', 'A5 own claim'])
        must(['push', '-q', 'origin', 'HEAD'])
        if scenario in ('behind', 'diverged'):
            peer = folder / ('peer-' + scenario)
            must(['clone', '-q', str(work.parent / (work.name + '-origin.git')), str(peer)])
            # bare HEAD 的預設分支可能不是 main，明確切換。
            must(['checkout', '-q', 'main'], peer)
            write_lf(peer / 'HANDOFF.md', read_lf(peer / 'HANDOFF.md').replace(owner, '`peer` ／ `Codex CLI`'))
            must(['commit', '-qam', 'peer busy'], peer)
            must(['push', '-q', 'origin', 'HEAD'], peer)
        if scenario in ('ahead', 'diverged'):
            write_lf(work / 'local-note', 'local commit\n')
            must(['add', 'local-note'])
            must(['commit', '-qm', 'local ahead'])
        if scenario == 'offline':
            must(['remote', 'set-url', 'origin', str(folder / 'absent-origin.git')])
        if scenario == 'no-upstream':
            must(['branch', '--unset-upstream'])
        if scenario == 'local-marker':
            write_lf(handoff, text.replace(owner, '`peer` ／ `Codex CLI`'))
        before = {str(p.relative_to(work)): p.read_bytes() for p in work.rglob('*')
                  if p.is_file() and '.git' not in p.relative_to(work).parts}
        if scenario == 'own':
            for invalid in ([str(work), '--write'], ['--all', '--root', str(folder), '--write'],
                            [str(work), '--write', '--owner', '無（已交棒）']):
                if run(cli + invalid).returncode == 0 or wiring.read_bytes() != before[str(wiring.relative_to(work))]:
                    bad.append('R03 無 owner／批次／空閒 writer 未拒絕')
        args = [str(work), '--codex-only', '--write', '--owner',
                '`someone-else` ／ `Codex CLI`' if scenario == 'other' else owner, '--allow-dirty']
        r = run(cli + args)
        if scenario != 'own':
            after = {str(p.relative_to(work)): p.read_bytes() for p in work.rglob('*')
                     if p.is_file() and '.git' not in p.relative_to(work).parts}
            if r.returncode == 0 or after != before:
                bad.append('R03 未拒絕或非零寫入：' + scenario)
            continue
        if r.returncode or read_lf(wiring) != read_lf(gen / '.codex/hooks.json'):
            bad.append('R03 自身 A5 claim 無法同步')
            continue
        if '更新：通過' not in r.stdout or '制度檢查：' not in r.stdout:
            bad.append('同步寫入後沒有分開回報更新與制度檢查')
        # B7／B8：驗最終文件，明確 stage，發布清標記快照。
        write_lf(handoff, read_lf(handoff).replace(owner, '無（已交棒）'))
        must(['add', 'HANDOFF.md', '.codex/hooks.json'])
        checked = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=work)
        if checked.returncode:
            bad.append('R03 同步後 B7 文件檢查失敗：' + checked.stdout)
        must(['commit', '-qm', 'B7 final snapshot'])
        must(['fetch', '-q', 'origin'])
        must(['push', '-q', 'origin', 'HEAD'])
        if '無（已交棒）' not in must(['show', 'origin/main:HANDOFF.md']).stdout or must(['status', '--porcelain']).stdout:
            bad.append('R03 B8 未清標記或工作樹不乾淨')
    return bad


def inventory_cli_problems(cli, folder, normal):
    """R05：active 失效不能冒充成功；archived 與重複路徑另驗。"""
    bad = []
    inv = folder / 'active-cases.json'
    active = {'path': str(normal), 'status': 'active'}
    missing = {'path': 'missing-active', 'status': 'active'}
    cases = [([active, missing], False),
             ([active, dict(missing, status='archived')], True),
             ([missing], False), ([active, active], False)]
    for i, (items, success) in enumerate(cases):
        write_lf(inv, json.dumps(items))
        r = run(cli + ['--inventory', str(inv)])
        if (r.returncode == 0) != success or (not success and '都已經是 v' in r.stdout):
            bad.append('R05 inventory CLI 結果錯誤 ' + str(i))
        if i == 0 and ('FAIL' not in r.stdout or '沒有完成' not in r.stdout):
            bad.append('R05 混合 active 失敗未列入彙總')
    return bad


def step_sync_regions(dest, tmp):
    """產生的區段與版本更替表（F36、D6、D16）。

    共用內容在部署文件裡只以一對標記圍住的區段出現：改標記裡的內容，同步要整段換回權威版；
    改標記外的內容，同步一個字都不能動。這一項餵合成的區段與真的 `AGENTS.md` 區段各跑一輪，
    順便釘住舊檔名、舊位置會被搬到新的，而且新舊兩份都在時不搬也不刪。
    """
    import sync_project as syncer

    name, insert = '共用結構', 'before-first-h2'
    rel = 'ARCHITECTURE.md'
    start, end = syncer.region_marks(rel, name)
    block = '%s source: src/kit v2026-01-01 -->\n共用的一段。\n%s' % (start, end)
    auth = '# 權威版\n\n%s\n\n## 其他\n' % block
    head, tail = '# 專案\n\n', '\n## 專案自己的段\n\n專案寫的內容。\n'
    bad = []

    def merge(authority, current, rel=rel, name=name, insert=insert):
        return syncer.merge_region(authority, current, rel, name, insert)

    # ① 標記裡被改過：整段換回，標記外原樣
    changed = head + block.replace('共用的一段。', '專案偷改的一段。') + tail
    new, note, err = merge(auth, changed)
    if err or new != head + block + tail:
        bad.append('標記裡被改過沒有整段換回，或動到標記外（%s）' % (err or note))
    # ② 已是權威版：不寫
    new, _, err = merge(auth, head + block + tail)
    if err or new is not None:
        bad.append('已是權威版還要寫（%s）' % (err or '有新內容'))
    # ③ 沒有標記：insert 兩種位置
    new, _, err = merge(auth, head + '## 第一個段\n\nx\n')
    if err or new != head + block + '\n\n## 第一個段\n\nx\n':
        bad.append('before-first-h2 沒有插在第一個「## 」前（%s）' % (err or new))
    new, _, err = merge(auth, head + '## 第一個段\n\nx\n', insert='end')
    if err or not new.endswith(block + '\n') or '## 第一個段' not in new:
        bad.append('insert=end 沒有接在檔尾（%s）' % (err or new))
    # ④ 權威版壞掉：報錯、不寫
    for why, authority in (('沒有標記', '# 權威版\n\n沒有區段\n'),
                           ('區段裡有佔位符', auth.replace('共用的一段。', '{{' + 'PROJECT_NAME' + '}}')),
                           ('只有開始標記', auth.replace(end, '')),
                           ('兩個開始標記', auth + block.split(chr(10))[0] + '\n')):
        new, _, err = merge(authority, head + block + tail)
        if not err or new is not None:
            bad.append('權威版%s卻沒報錯或照樣寫入' % why)
    # ⑤ 專案那份標記壞掉：報錯、不寫
    new, _, err = merge(auth, head + block.replace(end, '') + tail)
    if not err or new is not None:
        bad.append('專案的標記壞掉卻沒報錯或照樣寫入')
    # ⑥ 非 Markdown 的檔用 # 註解；同一個檔兩個區段各自換，中間的專案內容保留
    gi_start, gi_end = syncer.region_marks('.gitignore', '祕密樣式')
    if gi_start != '# 祕密樣式開始' or gi_end != '# 祕密樣式結束':
        bad.append('非 Markdown 的檔沒有用 # 註解當標記：%s／%s' % (gi_start, gi_end))
    two_auth = auth + '\n%s source: x -->\n第二段。\n%s\n' % syncer.region_marks(rel, '索引')
    two_cur = (head + block.replace('共用的一段。', '舊的') + '\n中間是專案的話。\n'
               + '%s source: x -->\n舊的第二段。\n%s\n' % syncer.region_marks(rel, '索引') + tail)
    text, failed = two_cur, False
    for region in (name, '索引'):
        out, _, err = merge(two_auth, text, name=region)
        if err:
            failed = True
            bad.append('同一個檔的第二個區段換不動：%s' % err)
            break
        if out is not None:
            text = out
    if not failed and ('中間是專案的話。' not in text or '舊的第二段。' in text
                       or '專案寫的內容。' not in text):
        bad.append('同一個檔兩個區段沒有各自換好，或動到區段之間的專案內容')

    # ⑦ 真的 AGENTS.md 共用制度走同一條路
    agents = read_lf(dest / 'AGENTS.md')
    a = agents.index(SHARED_START)
    b = agents.index(SHARED_END) + len(SHARED_END)
    stale = agents[:a] + agents[a:b].replace('### 協作目標', '### 舊目標', 1) + agents[b:]
    new, _, err = syncer.merge_region(agents, stale, 'AGENTS.md', syncer.SHARED_REGION, 'before-first-h2')
    if err or new != agents:
        bad.append('真的 AGENTS.md 共用制度沒有換回權威版（%s）' % (err or '無變更'))

    # ⑧ 版本更替表：舊的搬到新的、兩份都在不搬、都沒有就跳過
    def project(label, files):
        root = tmp / ('moves-' + label)
        for rel_path, body in files.items():
            path = root / rel_path
            path.parent.mkdir(parents=True, exist_ok=True)
            write_lf(path, body)
        return root

    old_rel, new_rel = syncer.MOVES[0]
    moved = project('one', {old_rel: '專案自己的內容\n'})
    plan = syncer.Plan()
    syncer.sync_moves(moved, plan)
    done, err = syncer.apply_plan(plan)
    if err or not (moved / new_rel).is_file() or (moved / old_rel).exists():
        bad.append('%s 沒有搬成 %s（%s）' % (old_rel, new_rel, err))
    elif read_lf(moved / new_rel) != '專案自己的內容\n':
        bad.append('搬檔動到了內容')
    both = project('both', {old_rel: '舊的\n', new_rel: '新的\n'})
    plan = syncer.Plan()
    syncer.sync_moves(both, plan)
    if plan.moves or 'MIGRATE' not in '\n'.join(plan.msgs):
        bad.append('新舊兩份都在卻照樣搬，或沒有列 MIGRATE')
    if not (both / old_rel).exists():
        bad.append('新舊兩份都在時刪掉了舊的')
    plan = syncer.Plan()
    syncer.sync_moves(project('none', {'README.md': 'x\n'}), plan)
    if plan.moves:
        bad.append('兩邊都沒有這個檔還是排了搬檔')
    # 搬檔排在寫檔之前：搬過去那一輪，更新算在新路徑上
    surgical_old, surgical_new = syncer.MOVES[-1]
    one = project('order', {surgical_old: '舊位置的內容\n'})
    plan = syncer.Plan()
    syncer.sync_moves(one, plan)
    if syncer.project_read(one, plan, surgical_new) != '舊位置的內容\n':
        bad.append('還沒套用的搬檔沒有算進新路徑的現況')

    # 負向：拿掉版本更替表的那一列，⑧ 的第一個情境必須看得出沒搬
    with patch.object(syncer, 'MOVES', ()):
        plan = syncer.Plan()
        syncer.sync_moves(project('neg', {old_rel: 'x\n'}), plan)
    if plan.moves:
        bad.append('負向測試未重現：清空版本更替表後仍排了搬檔')
    # 負向：區段比對只看字面，權威版改一個字就要看得出來
    new, _, err = merge(auth.replace('共用的一段。', '權威版改過了。'), head + block + tail)
    if err or new is None or '權威版改過了。' not in new:
        bad.append('負向測試未重現：權威版改了內容卻沒換過去')
    record('FAIL' if bad else 'OK', '產生的區段與版本更替', '；'.join(bad) if bad else
           '標記裡被改過整段換回、標記外不動、已是權威版不寫、兩種插入位置、權威版四種壞法與專案壞標記'
           '都報錯零寫入、同一檔兩個區段各自換、非 Markdown 用 # 註解、真的 AGENTS.md 共用制度同一條路；'
           '版本更替表搬檔保內容、兩份都在列 MIGRATE 不刪、搬檔先於寫檔；2 個負向測試')


def step_sync_scope(dest, tmp):
    import sync_project as sp
    folder = tmp / 'scope'
    folder.mkdir()
    folder = folder.resolve()  # Windows TEMP 可能是 8.3 短路徑；決策輸出已正規化。
    bad = []
    def must(args, cwd=None):
        r = run(['git', *args], cwd=cwd)
        if r.returncode:
            raise RuntimeError('scope fixture: git %s：%s' % (' '.join(args), (r.stderr or r.stdout).strip()))
        return r
    def project(name):
        p = folder / name
        shutil.copytree(dest, p, ignore=shutil.ignore_patterns('.git'))
        must(['init', '-q', '-b', 'main'], p)
        must(['add', '.'], p)
        must(['commit', '-qm', 'fixture'], p)
        return p
    normal = project('normal-worktrees-name')
    archived = project('archived')
    owner = fixture_origin(normal)
    fixture_origin(archived)
    linked = folder / 'arbitrary-checkout'
    must(['worktree', 'add', '-q', '-b', 'peer', str(linked)], normal)
    decisions = dict(sp.discover_decisions([folder], ['archived']))
    if decisions.get(normal, 'missing') is not None:
        bad.append('名字含 worktrees 的普通目錄被排除')
    if 'worktree' not in (decisions.get(linked) or ''):
        bad.append('任意名稱的真 worktree 未排除')
    if decisions.get(archived) != '明確排除':
        bad.append('明確排除未列原因')
    inv = folder / 'inventory.json'
    write_lf(inv, json.dumps([{'path': normal.name, 'status': 'active'},
                             {'path': archived.name, 'status': 'archived'}]))
    if dict(sp.inventory_decisions(inv)).get(archived) != 'inventory 已完結':
        bad.append('已完結專案未排除')
    cli = ungated_cli()
    r = run(cli + ['--inventory', str(inv)])
    if r.returncode or 'INCLUDE' not in r.stdout or 'EXCLUDE' not in r.stdout or '全域' not in r.stdout:
        bad.append('inventory CLI 範圍／排除原因未列出')
    bad.extend(inventory_cli_problems(cli, folder, normal))
    # 負向測試恢復「active 失效當正常排除」，走相同真 CLI 案例。
    mutant = folder / 'sync-mutant.py'
    source = read_lf(ROOT / 'tools/sync_project.py')
    write_lf(mutant, source.replace("reason = 'inventory active 無法處理：' + reason", 'reason = reason'))
    wrapper = ('import sys; sys.path.insert(0, %r); __file__=%r; '
               'exec(compile(open(%r, encoding="utf-8").read(), __file__, "exec"))'
               % (str(ROOT / 'tools'), str(ROOT / 'tools/sync_project.py'), str(mutant)))
    if not inventory_cli_problems([sys.executable, '-X', 'utf8', '-c', wrapper], folder, normal):
        bad.append('R05 負向測試沒抓到 active 失效被排除')
    bad.extend(sync_owner_cli_problems(cli, folder, dest))
    owner_mutant = folder / 'owner-mutant.py'
    first = source.index('def sync_owner_check(')
    last = source.index('\n\ndef preflight(', first)
    write_lf(owner_mutant, source[:first] +
             "def sync_owner_check(project, owner=None, writing=False):\n    return git_output(project, 'rev-parse', 'HEAD')\n"
             + source[last:].replace('blocked = deploy_gate()', 'blocked = []'))
    owner_wrapper = ('import sys; sys.path.insert(0, %r); __file__=%r; '
                     'exec(compile(open(%r, encoding="utf-8").read(), __file__, "exec"))'
                     % (str(ROOT / 'tools'), str(ROOT / 'tools/sync_project.py'), str(owner_mutant)))
    negative_folder = folder / 'owner-negative'
    negative_folder.mkdir()
    if not sync_owner_cli_problems([sys.executable, '-X', 'utf8', '-c', owner_wrapper], negative_folder, dest, ('other',)):
        bad.append('R03 移除資格檢查的 CLI 負向測試沒抓到錯誤寫入')
    write_lf(normal / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
    must(['commit', '-qam', 'A5 claim'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    # 真的寫入入口：dirty、占用、客製漂移都必須零寫入、非零退出。
    skill = normal / '.claude/skills/handoff/SKILL.md'
    original = read_lf(skill)
    def rejected(label, extra=()):
        before = skill.read_bytes()
        common = (normal / sp.SURGICAL).read_bytes()
        r = run(cli + [str(normal), '--write', '--owner', owner, *extra])
        if r.returncode == 0 or skill.read_bytes() != before or (normal / sp.SURGICAL).read_bytes() != common or label not in r.stdout:
            bad.append(label + ' preflight 沒擋／已有寫入')
    write_lf(normal / 'note', 'unfinished\n')
    rejected('dirty')
    (normal / 'note').unlink()
    write_lf(normal / 'HANDOFF.md', '- **工作中**：`peer` ／ `Codex CLI`\n')
    must(['commit', '-qam', 'busy'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('占用')
    write_lf(normal / 'HANDOFF.md', '- **工作中**：' + owner + '\n')
    write_lf(skill, original + '\nproject custom rule\n')
    must(['commit', '-qam', 'custom'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('客製漂移')
    r = run(cli + [str(normal), '--write', '--owner', owner, '--accept-drift', '.claude/skills/handoff/SKILL.md'])
    if r.returncode or 'project custom rule' in read_lf(skill):
        bad.append('明確接受單檔漂移後仍無法同步')
    must(['add', '.'], normal)
    must(['commit', '-qm', 'synced'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    checker = normal / sp.SURGICAL
    original_checker = read_lf(checker)
    write_lf(checker, original_checker + '\n# project custom implementation\n')
    must(['commit', '-qam', 'custom checker'], normal)
    must(['push', '-q', 'origin', 'HEAD'], normal)
    rejected('客製漂移')
    write_lf(checker, original_checker)
    # 反向測試：把新 preflight 拿掉，客製漂移會真的被覆蓋。
    write_lf(skill, original + '\nproject custom rule\n')
    plan = sp.sync(normal, dest)
    done, error = sp.apply_plan(plan)
    if error or '.claude/skills/handoff/SKILL.md' not in done or 'project custom rule' in read_lf(skill):
        bad.append('移除 preflight 的負向測試未重現覆蓋')
    record('FAIL' if bad else 'OK', '同步範圍與前置檢查', '；'.join(bad) if bad else
           '真 worktree／含 worktrees 普通目錄／已完結 inventory；R03 自身 writer→同步→B7→B8、七種資格拒絕與負向變異；R05 active 失效、archived、重複路徑與 CLI 負向變異；dirty／占用／整份檔與共用程式漂移拒絕且零寫入')


def sync_mode_problems(sp, dest, tmp):
    """同一套斷言用於現行實作及移除 copymode 的負向變異。"""
    from unittest import mock
    import stat
    def must(args, cwd=None):
        result = run(args, cwd=cwd)
        if result.returncode:
            raise RuntimeError('%r: %s' % (args, result.stderr))
        return result
    work = tmp / 'mode-upgrade'
    work.mkdir(parents=True, exist_ok=True)
    wrapper = work / '.bootstrap/hooks/git-freshness.sh'
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    original = read_lf(dest / '.bootstrap/hooks/git-freshness.sh')
    write_lf(wrapper, original + '\n# before upgrade\n')
    wrapper.chmod(0o755)
    must(['git', 'init', '-q', work.as_posix()])
    must(['git', 'config', 'core.filemode', 'true'], work)
    must(['git', 'add', '.'], work)
    must(['git', 'update-index', '--chmod=+x', '.bootstrap/hooks/git-freshness.sh'], work)
    must(['git', 'commit', '-qm', 'before mode upgrade'], work)
    plan = sp.Plan()
    plan.update(wrapper, '.bootstrap/hooks/git-freshness.sh', original + '\n# after upgrade\n')
    bad = []
    copier = sp.shutil.copymode
    with mock.patch.object(sp.shutil, 'copymode', wraps=copier) as copied:
        done, error = sp.apply_plan(plan)
        if copied.call_args_list != [mock.call(wrapper, wrapper.with_name('git-freshness.sh.sync-tmp'))]:
            bad.append('替換前未複製既存 mode')
    if error or done != ['.bootstrap/hooks/git-freshness.sh'] or '# after upgrade' not in read_lf(wrapper):
        bad.append('升級內容未完成')
    if os.name == 'posix':
        if stat.S_IMODE(wrapper.stat().st_mode) != 0o755:
            bad.append('0755 升級後 mode 改變')
        diff = must(['git', 'diff', '--summary'], work).stdout
        if 'mode change' in diff:
            bad.append('Git 出現 mode change')
        try:
            result = run([str(wrapper)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
            if result.returncode or '[facts]' not in result.stdout:
                bad.append('升級後原始 wrapper 無法直接執行')
        except OSError:
            bad.append('升級後原始 wrapper 拒絕執行')
        ordinary = work / 'config.txt'
        write_lf(ordinary, 'before')
        ordinary.chmod(0o640)
        config_plan = sp.Plan()
        config_plan.update(ordinary, 'config.txt', 'after')
        if sp.apply_plan(config_plan)[1] or stat.S_IMODE(ordinary.stat().st_mode) != 0o640:
            bad.append('一般檔案 0640 未保留')
    before = wrapper.read_bytes()
    with mock.patch.object(sp.shutil, 'copymode', side_effect=OSError('fixture denied')):
        done, error = sp.apply_plan(plan)
    if done or not error or wrapper.read_bytes() != before:
        bad.append('權限複製失敗仍替換原檔或回報成功')
    # 新依賴沒有原檔，應照原本的建立流程，不向不存在的路徑複製權限。
    missing = work / 'new.cmd'
    new_plan = sp.Plan()
    new_plan.update(missing, 'new.cmd', 'new')
    with mock.patch.object(sp.shutil, 'copymode', side_effect=OSError('must not copy')):
        if sp.apply_plan(new_plan)[1] or read_lf(missing) != 'new':
            bad.append('新增依賴被既存 mode 流程擋住')
    return bad


def step_sync_mode(dest, tmp):
    """2026-11-03：同步升級要保留 mode；Windows 只驗呼叫與失敗契約。"""
    import sync_project as sp
    import types
    bad = sync_mode_problems(sp, dest, tmp / 'current-mode')
    source = read_lf(ROOT / 'tools/sync_project.py')
    mutant = types.ModuleType('sync_mode_mutant')
    mutant.__file__ = str(ROOT / 'tools/sync_project.py')
    exec(compile(source.replace('shutil.copymode(path, tmp)', 'pass'), mutant.__file__, 'exec'), mutant.__dict__)
    if not sync_mode_problems(mutant, dest, tmp / 'mutant-mode'):
        bad.append('移除 mode 保留的負向變異未失敗')
    record('FAIL' if bad else 'OK', '同步升級 mode', '；'.join(bad) if bad else
           ('POSIX 0755／0640、原始 wrapper 直接執行、Git 無 mode diff；' if os.name == 'posix' else
            'Windows 僅驗 copymode 呼叫契約（非 POSIX 實測）；') +
           '複製失敗保留原檔、新增依賴、移除保留的負向變異')


def step_sync_skill_parts(dest, tmp):
    """舊專案只有單檔 SKILL.md：同步要補上五個新檔，而且入口最後才寫（2026-11-10）。

    只看 sync() 算出來的計畫，不寫入、不碰同步資格檢查（那由「同步資格」等項目守）。
    """
    import sync_project as syncer
    parts = [SKILL_DIR + name for name in SKILL_FILES if name != 'SKILL.md']
    entry = SKILL_DIR + 'SKILL.md'

    def planned(project, **kw):
        plan = syncer.sync(project, dest, **kw)
        return [rel for _, _, rel in plan.writes], '\n'.join(plan.msgs)
    old = tmp / 'parts-old'
    (old / SKILL_DIR).mkdir(parents=True)
    write_lf(old / entry, '---\nname: handoff\ndescription: old\n---\n\n單檔舊版\n')
    write_lf(old / (SKILL_DIR + 'notes-local.md'), '專案就地加的檔\n')
    writes, msgs = planned(old)
    bad = []
    if any(rel not in writes for rel in parts):
        bad.append('有入口的舊專案沒有補齊五個新檔')
    if entry not in writes or any(writes.index(rel) > writes.index(entry) for rel in parts if rel in writes):
        bad.append('入口不是 skill 檔裡最後寫的')
    if 'EXTRA' not in msgs or 'notes-local.md' not in msgs:
        bad.append('skill 目錄裡不認得的檔沒有被列出來')
    # 沒有這套 skill 的專案不能被補裝；Codex 限定同步也不能動 skill。
    bare = tmp / 'parts-bare'
    bare.mkdir()
    write_lf(bare / 'README.md', 'x\n')
    writes, _ = planned(bare)
    if any(rel.startswith(SKILL_DIR) for rel in writes):
        bad.append('沒有 handoff skill 的專案被補裝了模式檔')
    writes, _ = planned(old, codex_only=True)
    if any(rel.startswith(SKILL_DIR) for rel in writes):
        bad.append('Codex 限定同步動了 skill 目錄')
    # 負向：WHOLE 裡沒有模式檔時，這項檢查必須看得出「沒補齊」。
    with patch.object(syncer, 'WHOLE', tuple(rel for rel in syncer.WHOLE if rel not in syncer.SKILL_PARTS)):
        writes, _ = planned(old)
    if all(rel in writes for rel in parts):
        bad.append('負向測試未重現：WHOLE 拿掉模式檔後仍顯示補齊')
    record('FAIL' if bad else 'OK', '同步補齊模式檔', '；'.join(bad) if bad else
           '只有單檔的舊專案會補上五個新檔、入口最後寫、不認得的檔列為 EXTRA；沒有 skill 的專案與 Codex 限定同步不動；1 個負向測試')


def step_sync_shared_section(dest, tmp):
    """AGENTS.md 共用制度的同步（2026-11-14，v3 Q34 前置）。

    v3 的必守條件住在 AGENTS.md 標記之間，新 skill 指向那一節；同步器只發 skill 的話，
    舊專案會拿到一個指向空白的 skill，而且沒有徵兆。這裡釘：沒有就插在第一個「## 」前、
    舊版就整段換掉、標記外一個字不動、已是權威版不寫、標記壞掉就 FAIL 不寫、
    舊交接段落列成 MIGRATE、AGENTS.md 排在 skill 入口之前寫。
    """
    import sync_project as syncer
    entry = SKILL_DIR + 'SKILL.md'
    block_src = read_lf(dest / 'AGENTS.md')
    a = block_src.index(SHARED_START)
    b = block_src.index(SHARED_END) + len(SHARED_END)
    block = block_src[a:b]
    head = '# AGENTS.md — 舊專案\n\n> 最後更新：2026-01-01\n\n'
    body = '## 專案是什麼\n\n專案自己的內容。\n\n## 跨模型／跨機器協作規範\n\n舊規則。\n'
    # AGENTS.md 另外還有「按需讀取」那個產生的區段（insert=end）：舊專案沒有，同步會補在檔尾。
    extra = [name for name, _ in syncer.REGIONS['AGENTS.md'] if name != syncer.SHARED_REGION]
    tails = []
    for name in extra:
        start, end = syncer.region_marks('AGENTS.md', name)
        a = block_src.rfind('\n', 0, block_src.index(start)) + 1
        b = block_src.index(end) + len(end)
        tails.append(block_src[a:b])

    def whole(text):
        """同步完該長成什麼：標記外原樣，再補上還沒有的區段。"""
        for tail in tails:
            text = text + '\n' + tail + '\n'
        return text

    def project(name, agents):
        p = tmp / ('shared-' + name)
        (p / SKILL_DIR).mkdir(parents=True)
        write_lf(p / entry, '---\nname: handoff\ndescription: old\n---\n\n舊版\n')
        write_lf(p / 'AGENTS.md', agents)
        return p

    def run(p):
        plan = syncer.sync(p, dest)
        writes = {rel: text for _, text, rel in plan.writes}
        order = [rel for _, _, rel in plan.writes]
        return plan, writes, order, '\n'.join(plan.msgs)

    bad = []
    plan, writes, order, msgs = run(project('fresh', head + body))
    new = writes.get('AGENTS.md')
    if new is None:
        bad.append('沒有共用制度的專案沒有補上')
    else:
        if new != whole(head + block + '\n\n' + body):
            bad.append('補上的位置不在第一個「## 」前，或動到標記外的內容')
        if 'AGENTS.md' in order and entry in order and order.index('AGENTS.md') > order.index(entry):
            bad.append('AGENTS.md 排在 skill 入口之後寫')
    if 'MIGRATE AGENTS.md' not in msgs or '跨模型／跨機器協作規範' not in msgs:
        bad.append('標記外的舊交接段落沒有列成 MIGRATE')

    old_block = block.replace('### 協作目標', '### 舊目標', 1)
    _, writes, _, _ = run(project('stale', head + old_block + '\n\n' + body))
    if writes.get('AGENTS.md') != whole(head + block + '\n\n' + body):
        bad.append('舊版共用制度沒有整段換成權威版，或動到標記外')

    _, writes, _, _ = run(project('same', whole(head + block + '\n\n## 專案是什麼\n\nx\n')))
    if 'AGENTS.md' in writes:
        bad.append('已是權威版還是寫了 AGENTS.md')

    # 2026-11-21（v3 Q58）：專案規則放在「## 專案專用」的「### 專用規則」、從 1 編號；舊專案標記外的
    # 「## 鐵律」與 Q56 版接在結束標記後的編號清單都要列 MIGRATE、不改寫，新版的專用規則不列。
    legacy_rules = whole(head + block + '\n\n## 鐵律（違反會造成實際損害）\n\n1. 舊規則。\n')
    continued = whole(head + block + '\n8. 舊的接續編號規則。\n')
    current = whole(head + block + '\n\n## 專案專用\n\n### 專用規則\n\n1. 新規則。\n')
    for name, text, label in (('legacy-rules', legacy_rules, '## 鐵律'),
                              ('continued-rules', continued, '結束標記後接著共用規則編號的清單')):
        _, writes, _, msgs = run(project(name, text))
        if label not in msgs or 'v3 Q58' not in msgs:
            bad.append('標記外的「%s」沒有列成 MIGRATE（v3 Q58）' % label)
        if 'AGENTS.md' in writes:
            bad.append('標記外有「%s」時改寫了 AGENTS.md' % label)
    _, _, _, msgs = run(project('current-rules', current))
    if 'v3 Q58' in msgs:
        bad.append('新版的「### 專用規則」被誤列成 MIGRATE')
    with patch.object(syncer, 'legacy_rule_sections', lambda text: []):
        _, _, _, msgs = run(project('legacy-rules-neg', legacy_rules))
    if 'v3 Q58' in msgs:
        bad.append('負向測試未重現：拿掉舊規則偵測後仍列了 MIGRATE')

    broken = {
        '只有開始標記': head + block.replace(SHARED_END, '') + body,
        '兩個開始標記': head + block + '\n' + block.split('\n', 1)[0] + '\n' + body,
        '結束標記在前': head + SHARED_END + '\n' + block.replace(SHARED_END, '') + '\n' + body,
    }
    for name, text in broken.items():
        plan, writes, _, _ = run(project('broken-%d' % len(bad) + name, text))
        if 'AGENTS.md' in writes or not any('AGENTS.md' in e for e in plan.errors):
            bad.append('標記壞掉沒有 FAIL 或照樣寫入：' + name)

    # 負向：同步器拿掉共用制度這一步時，上面第一個情境必須看得出「沒補上」。
    with patch.object(syncer, 'sync_shared_section', lambda *a, **k: None):
        _, writes, _, _ = run(project('neg', head + body))
    if 'AGENTS.md' in writes:
        bad.append('負向測試未重現：拿掉共用制度同步後仍寫了 AGENTS.md')
    record('FAIL' if bad else 'OK', '同步共用制度', '；'.join(bad) if bad else
           '沒有就插在第一個「## 」前、舊版整段換掉、標記外不動、已是權威版不寫、'
           '3 種壞標記 FAIL 不寫、舊交接段落、「## 鐵律」與接續編號清單列 MIGRATE、新版專用規則不列、'
           'AGENTS.md 先於 skill 入口；2 個負向測試')
