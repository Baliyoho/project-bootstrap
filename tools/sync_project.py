#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把範本的最新內容推到已經部署過的專案（本 repo 唯一的「發佈」工具）。

為什麼有這支：`verify_bootstrap.py` 只驗**權威版對不對**，沒有任何東西負責把它**發下去**，
所以歷來每次同步都是手工的。2026-10-30 盤點這台機器時，9 個裝過骨架的專案得用 find 掃才
找得出來，而且其中 4 個留著上一輪覆蓋了卻沒 commit 的殘留——手工做 7 次，漏掉是遲早的。

搭配 `git-freshness.sh` 的版本偵測一起用：偵測負責「讓你知道哪個落後」（落後的專案開場
會自己講），這支負責「一行把它修好」。只有後者的話，你還是得先想起來有哪些專案。

用法（在本 repo 根目錄執行）：
  python -X utf8 tools/sync_project.py ../my-project           # 預演，只印要改什麼
  python -X utf8 tools/sync_project.py ../my-project --owner '<本 session 工作中欄位完整值>' --write
  python -X utf8 tools/sync_project.py --all --root ../projects --exclude archived-project
  python -X utf8 tools/sync_project.py --inventory ../private-projects.json
  python -X utf8 tools/sync_project.py --all                 # 批次僅預演；逐專案 A1–A5 後寫入

**寫入前核對部署內容的驗證紀錄**（F35，Q94）：現在這份部署內容要有已提交的 macOS 完整驗證與 Windows 部署驗證通過
紀錄（`docs/deploy-verified.json`），缺一筆就不寫；預演照跑，只印提醒。

**本工具只改檔案，不 commit、不 push。** 那是交接程序（skill B7／B8）的事：專案的工作樹
可能有別人未提交的變更，替它 commit 會把那些一起包進去——而「明確 stage 需要的檔案」正是
B7 存在的理由。跑完請到各專案照 B 模式收尾。

**本工具不做「補裝」**：專案缺哪個檔就跳過哪個；唯一例外是已裝 Codex 接線的專案升級時，
補齊它新增依賴的 Windows 啟動器。沒有 `.codex/hooks.json` 就不補。在既有專案上
補一套不完整的骨架是 skill 的模式 0 該做的事，而且動手前要先把清單給使用者看過。

兩份 hook 接線（`.claude/settings.json`、`.codex/hooks.json`）是 2026-10-30 才補進來的，
補的理由寫在 WIRING 那段註解——它們是 JSON，塞不進 `source:` 版本標記，所以落後偵測也
看不到它們，三個專案就這樣停在舊版 matcher 一年半。

Python 版本下限見下面的 MIN_PY 與 `verify_bootstrap.py` 檔頭那一段（查核報告 F14）。
"""
import argparse
import copy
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

# Python 版本下限（F14）。在檔頭就擋，訊息要說「版本太舊」：高於下限的 API 不會在
# 啟動時失敗，而是執行到那一行才炸，那種形狀沒人會聯想到版本。跟安裝程式、開發環境同一個下限，
# 由「Python 版本下限」那一項檢查釘住。
MIN_PY = (3, 12)
if sys.version_info < MIN_PY:
    sys.exit('需要 Python %d.%d 以上，本機是 %d.%d——請改用較新的 python'
             % (MIN_PY + sys.version_info[:2]))

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from verify_bootstrap import extract  # noqa: E402  重用範本抽取，不另寫一份
import deploy_records  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

# --all 的預設根目錄。其他位置用 --root 指定，不必改程式；固定範圍用私人 inventory。
ROOTS = (pathlib.Path.home() / 'Desktop',)

# 每個範本怎麼更新只寫在 src/kit/owners.json，下面幾個名字的值都由它算出來，這裡不另列一份。
# whole／seed 是通用的：整份換／不碰。其他三種每個檔都有專屬的處理程式，
# 所以 owners.json 多一個或少一個這種檔就停，不猜怎麼處理。
OWNERS_FILE = ROOT / 'src' / 'kit' / 'owners.json'


INSERTS = ('before-first-h2', 'end')


def load_owners(path=OWNERS_FILE):
    """owners.json 的 files，驗過格式；依檔案裡的順序。"""
    data = json.loads(path.read_text(encoding='utf-8'))
    files = data.get('files') if isinstance(data, dict) and data.get('schema') == 1 else None
    if not isinstance(files, dict) or not files:
        raise ValueError('owners.json 格式不對')
    for rel, entry in files.items():
        update = entry.get('update') if isinstance(entry, dict) else None
        if update not in ('whole', 'region', 'regions', 'wiring', 'key', 'lines', 'seed'):
            raise ValueError('owners.json 的 %s 更新方式不認得' % rel)
        regions = entry.get('regions', ())
        if (update == 'regions') != bool(regions):
            raise ValueError('owners.json 的 %s：update=regions 與 regions 清單要一起有' % rel)
        for region in regions:
            if not isinstance(region, dict) or not isinstance(region.get('name'), str) or not region['name']:
                raise ValueError('owners.json 的 %s 區段要寫成 {"name": ..., "insert": ...}' % rel)
            if region.get('insert') not in INSERTS:
                raise ValueError('owners.json 的 %s 區段 %s 的 insert 不認得（只有 %s）'
                                 % (rel, region['name'], '、'.join(INSERTS)))
    return files


RETIRED_FILE = ROOT / 'src' / 'kit' / 'retired.json'


def load_retired(path=RETIRED_FILE):
    """retired.json：搬走的共用檔（舊位置, 新位置, 歷來發布版本的雜湊）與可直接換新的無標記檔。"""
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema') != 1:
        raise ValueError('retired.json 格式不對')
    moves = tuple((m['from'], m['to'], frozenset(m['digests'])) for m in data.get('moves', ()))
    replace = {rel: frozenset(v) for rel, v in data.get('replace', {}).items()}
    return moves, replace


def load_updates(path=OWNERS_FILE):
    """{範本路徑: 更新方式}，依 owners.json 的順序。"""
    return {rel: entry['update'] for rel, entry in load_owners(path).items()}


def by_update(updates, kind):
    return tuple(rel for rel, update in updates.items() if update == kind)


OWNERS = load_owners()
UPDATES = {rel: entry['update'] for rel, entry in OWNERS.items()}
RETIRED, REPLACEABLE = load_retired()

# 整份覆蓋就對的檔：純制度內容，沒有任何專案專屬的值。
# handoff skill 是一個目錄：入口 SKILL.md 加模式、理由與環境差異檔。
# 模式檔排在入口前面寫：寫到一半失敗時，舊入口還在而且不會提到模式檔，多出來的檔不會被讀到；
# 反過來先換入口，就會留下一個指向不存在檔案的新入口。
SKILL_DIR = '.bootstrap/handoff/'
SKILL_ENTRY = SKILL_DIR + 'SKILL.md'
# Q117、Q138：內容搬到工具中立的 .bootstrap/，Claude Code 的 .claude/skills/handoff/ 只剩指標。
# 舊版專案在那裡放的是整份 skill：看到它就當成有裝骨架，升級時補齊新位置、舊檔照 RETIRED 處理。
LEGACY_SKILL_DIR = '.claude/skills/handoff/'
LEGACY_SKILL = LEGACY_SKILL_DIR + 'SKILL.md'
LEGACY_HOOKS = '.claude/hooks/'
# Q115（2026-12-18）：交接程式。有 handoff skill 的已部署專案升級時一併補上，skill 的正常路徑靠它。
HANDOFF_PROGRAM = '.bootstrap/handoff.py'
# 接棒與交棒 hook（2026-12-31 起）：跟交接程式一樣，有 handoff skill 的已部署專案升級時補上。
TURN_SCRIPT = 'handoff-turn.sh'
TURN_FILES = ('.bootstrap/hooks/' + TURN_SCRIPT, '.bootstrap/handoff_turn.py')
SELF_CHECK = ('.bootstrap/self-check/SKILL.md', '.bootstrap/self-check/report.tmpl',
              '.claude/skills/self-check/SKILL.md', '.agents/skills/self-check/SKILL.md')
SKILL_PARTS = tuple(rel for rel in by_update(UPDATES, 'whole')
                    if rel.startswith(SKILL_DIR) and rel != SKILL_ENTRY)
WHOLE = SKILL_PARTS + (SKILL_ENTRY,) + tuple(
    rel for rel in by_update(UPDATES, 'whole') if not rel.startswith(SKILL_DIR))
# 手術式更新：這一份混了「共用程式」與「專案自己的設定」，整份蓋過去會把設定洗掉。
SURGICAL = 'tools/check_system.py'
SETTINGS_START = '# ── 專案設定（部署後依實際情況調整）'
SETTINGS_END = '# ── 專案設定結束'

# hook 接線（JSON）：只換「指向骨架那兩個 .sh」的那幾組，專案自己加的 permissions、env
# 與額外 hook 原樣保留。整份覆蓋會把那些洗掉，而不同步的代價 2026-10-30 現形：
# 2026-09-13 把 3.9 的 PreToolUse matcher 補成 `Bash|PowerShell` 之後，三個專案一直停在
# 舊的 `Bash`，而那台機器的主 shell 正是 PowerShell——pre-push 防呆整個不會觸發，而且
# 完全沒有徵兆。JSON 塞不進 `source:` 版本標記，落後偵測同樣看不到它們，所以這份清單
# 是這兩個檔唯一的守門人。
WIRING = by_update(UPDATES, 'wiring')
BASE_SCRIPTS = ('git-freshness.sh', 'pre-push-handoff.sh')
OWNED_SCRIPTS = BASE_SCRIPTS + (TURN_SCRIPT,)
CODEX_WIRING = '.codex/hooks.json'
CODEX_LAUNCHER = '.bootstrap/hooks/codex-hook.cmd'
# Codex 的執行規則（Q68 (a)）：有 Codex 接線的專案就補上，跟 Windows 啟動器同一個條件。
CODEX_RULES = '.codex/rules/handoff.rules'

# Q119：有共用 hook 的專案補齊 Antigravity 接線。既有同名檔可能是舊版或專案自訂。
AG_WIRING = '.agents/hooks.json'
AG_WRAPPER = '.bootstrap/hooks/ag-wrap.sh'

# 只補單一欄位／單一行，其餘歸專案自己。
PARTIAL = by_update(UPDATES, 'lines')
# 刻意不同步：部署後就歸專案自己，內容會長成專案的樣子（副本拓撲見 ARCHITECTURE.md）。
# 這份清單唯一的用途是讓 verify_bootstrap 的「同步清單涵蓋骨架」對得起來——新增一份範本
# 卻忘了歸類，會在那裡 FAIL，而不是安靜地沒人同步（那正是 WIRING 兩個檔踩過的坑）。
INSTANCE = by_update(UPDATES, 'seed')

# 版本更替表（D16）：新穩定版生效時，已部署專案裡的舊檔名與舊位置改成新的。只搬檔，內容
# 原樣保留；搬完才輪到區段與欄位的更新，所以更新算在新路徑上。新舊兩邊都有檔時不搬，列
# MIGRATE 要人工合——哪一份才是真的只有人知道。
MOVES = (('ARCHITECT.md', 'ARCHITECTURE.md'),
         ('docs/ai-notes/roadmap.md', 'docs/roadmap.md'),
         ('tools/check_docs.py', 'tools/check_system.py'))
BUSY_FIELD = '- **工作中**：無（已交棒）'
# v4 的 HANDOFF 欄位名：舊名 → 新名。hook 只讀「工作中」，不受影響。
HANDOFF_RENAMES = (('- **待續分支**', '- **工作分支**'), ('權威分支：', '預設分支：'),
                   ('## 服務查證與期望快照', '## 專案驗證與期望快照'))
VERIFY_FIELD = '- **驗證指令**：%s'
DEFAULT_VERIFY = '`python -X utf8 tools/verify_state.py`（沒有 `python` 就用 `python3`）'
OUTSIDE_SECTION = ['## repo 外成果', '',
                   '- <未填：有 repo 外的成果就寫位置、已確認的狀態、待辦；沒有就寫「無」>', '']
# .gitignore 是產生的區段（F43a）：範本給的排除規則整段發，專案自己要排除的檔寫在標記外。
# 只補幾行的話，舊專案永遠拿不到其餘的排除規則，而且沒有徵兆。
# CLAUDE.md 整份換（Q65：只由程式寫，恰好 `@AGENTS.md` 一行）。
# 已發布過的版本照樣換掉；專案自己加過內容的，當客製漂移拒絕，要人工比對後才換。
# AGENTS.md 屬於 PARTIAL：必守條件在開始／結束標記之間的「共用制度」，skill 也指向那一節。只同步 skill 的話，舊專案的
# skill 會指向一節不存在的內容，而且沒有任何徵兆。所以同步器只管標記之間那一段：
# 有就整段換成權威版，沒有就插在第一個「## 」標題前面；標記外的內容一個字都不動。
# 舊版的交接段落（開工第一件事、跨模型／跨機器協作規範）可能跟新條件重疊或矛盾，
# 同步器不刪，只列出來要人工比對——刪專案自己寫的規則是使用者的決定。
# 產生的區段（共用協作文件結構的通則 1，D3、D6）：部署文件裡的共用內容只以一對標記圍住的
# 區段出現，更新時整段換，標記外屬於專案、一個字都不動。哪個檔有哪些區段、沒有時插在哪，
# 只寫在 owners.json；標記的字樣由檔名決定（Markdown 用 HTML 註解，其餘用 # 註解），
# 所以範本與已部署專案不必各記一份標記字串。
REGIONS = {rel: tuple((r['name'], r['insert']) for r in entry.get('regions', ()))
           for rel, entry in OWNERS.items() if entry.get('regions')}
SHARED_REGION = '共用制度'
SHARED_START = '<!-- %s開始' % SHARED_REGION
SHARED_END = '<!-- %s結束 -->' % SHARED_REGION
LEGACY_HANDOFF_HEADINGS = ('## 開工第一件事', '## 跨模型／跨機器協作規範')
# 專案規則（v3 Q58）放在結束標記後「## 專案專用」的「### 專用規則」，
# 從 1 自己編號。舊專案標記外的「## 鐵律」、或 Q56 版緊接在結束標記後的編號清單，是專案自己的內容，
# 同步不改寫，只提示人工搬。
LEGACY_RULES_HEADING = '## 鐵律'

# 有專屬處理程式的檔：owners.json 跟這裡對不上就是有檔沒人處理，或處理程式指向不存在的檔。
HANDLED = {'region': {SURGICAL}, 'key': set(),
           'lines': {'HANDOFF.md'},
           'regions': set(REGIONS),
           'wiring': {'.claude/settings.json', '.codex/hooks.json'}}
for _kind, _expected in HANDLED.items():
    if set(by_update(UPDATES, _kind)) != _expected:
        raise SystemExit('owners.json 的 %s 檔是 %s，同步器只會處理 %s：先改同步器再改 owners.json'
                         % (_kind, sorted(by_update(UPDATES, _kind)), sorted(_expected)))
if SKILL_ENTRY not in by_update(UPDATES, 'whole') or len(set(WHOLE)) != len(WHOLE):
    raise SystemExit('owners.json 缺 handoff skill 入口，或整份覆蓋清單重複')


def read(p):
    return p.read_text(encoding='utf-8') if p.exists() else None


def write(p, text):
    # 不用 Path.write_text(newline='')：那個參數要 3.10，見 verify_bootstrap.write_lf。
    with open(p, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


def split_settings(text, require_end):
    """切成（含起始標記的前段、專案設定、從結束標記起的後段）。切不開就回 None。"""
    lines = text.split('\n')
    i = next((k for k, l in enumerate(lines) if l.startswith(SETTINGS_START)), None)
    if i is None:
        return None
    j = next((k for k, l in enumerate(lines) if k > i and l.startswith(SETTINGS_END)), None)
    if j is None:
        if require_end:
            return None
        # 舊副本還沒有結束標記：退回用「設定區塊後的第一個非設定常數」當邊界。
        j = next((k for k, l in enumerate(lines) if k > i and l.startswith('COUNT_RE')), None)
        if j is None:
            return None
    return lines[:i + 1], lines[i + 1:j], lines[j:]


def merge_check_system(authority, current):
    """權威版的程式 ＋ 專案自己的設定。任一邊切不開就不動它（寧可不改，不要默默洗掉設定）。"""
    a = split_settings(authority, require_end=True)
    c = split_settings(current, require_end=False)
    if a is None:
        return None, '權威版切不出設定區塊（範本的標記被改壞了？）'
    if c is None:
        return None, '專案這份切不出設定區塊，不敢動——請人工比對'
    return '\n'.join(a[0] + c[1] + a[2]), None


def known_hook_commands(script):
    """只承認已發布的命令形狀，不用 shell 解析猜所有權（2026-11-03／R01）。

    Q117 把腳本從 .claude/hooks/ 搬到 .bootstrap/hooks/：兩個位置的形狀都認，舊接線才會被換成新的，
    而不是當成專案自己的 hook 留著、再補一組新的（同一支腳本掛兩次）。"""
    if script == TURN_SCRIPT:       # 後面的參數說是哪個事件；Codex 只接 prompt，多一個工具名，另有 Windows 的形狀
        unix = 'bash "$(git rev-parse --show-cdup).bootstrap/hooks/%s" ' % script
        return {unix + 'prompt', unix + 'title', unix + 'prompt codex',
                'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\').bootstrap\\hooks\\codex-hook.cmd" ' + script + ' prompt codex'}
    found = set()
    for unix, win in (('.claude/hooks/', '.claude\\hooks\\'), ('.bootstrap/hooks/', '.bootstrap\\hooks\\')):
        found |= {
            'bash ' + unix + script,
            'bash "$(git rev-parse --show-cdup)' + unix + script + '"',
            'cmd /d /c "$(git rev-parse --show-cdup)' + unix + 'codex-hook.cmd" ' + script,
            'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\')' + win + 'codex-hook.cmd" ' + script,
            'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\')' + win + 'codex-hook.cmd" ' + script
            + '; exit $LASTEXITCODE',
        }
    return found


def handler_scripts(handler):
    """這一個 handler 可確認由骨架擁有哪些腳本。

    `commandWindows` 也要看（2026-11-02）：Codex 的 Windows 接線把腳本名寫在那一欄，
    只看 `command` 的話「只有 Windows 命令」的 handler 會被當成專案自己的，於是骨架
    永遠不更新它，而落後的接線沒有任何徵兆。
    """
    if not isinstance(handler, dict):
        return frozenset()
    if handler.get('type') != 'command':
        return frozenset()
    commands = [handler[k] for k in ('command', 'commandWindows') if k in handler]
    for script in OWNED_SCRIPTS:
        if commands and all(isinstance(cmd, str) and cmd in known_hook_commands(script)
                            for cmd in commands):
            return frozenset((script,))
    return frozenset()


def scripts_in(group):
    """這一組 hook 裡可確認的骨架 handler；僅提到檔名不代表所有權。"""
    if not isinstance(group, dict):
        return frozenset()
    found = set()
    for h in group.get('hooks', []):
        found.update(handler_scripts(h))
    return frozenset(found)


def merge_group(auth_group, cur_group, event, key):
    """合併一組：骨架擁有的是**指向骨架腳本的那幾個 handler**，不是整組。

    2026-11-02 修（查核報告 F02）。舊版是 `cur[at] = deepcopy(g)`——只要一組裡有骨架
    handler，整組就被當成骨架的。於是專案把自己的 hook 加在同一組裡（`hooks` 陣列本來
    就能放多個，這是完全合法的形狀）就會被**靜默刪掉**，而輸出還寫著「專案其他設定原樣
    保留」。既有測試把專案的 hook 放在另一組，所以一直沒碰到這個形狀。

    組層設定（`matcher` 等）仍歸骨架：2026-09-13 那次事故要修的正是 matcher。但如果這
    一組裡有專案自己的 handler，而權威版又要改這一組的 matcher，那就會連專案那個
    handler 的觸發條件一起換掉——這種情況**拒絕並說清楚**，不要猜。
    """
    foreign = [h for h in cur_group.get('hooks', []) if not handler_scripts(h)]
    auth_own = [h for h in auth_group.get('hooks', []) if handler_scripts(h)]
    meta_now = {k: v for k, v in cur_group.items() if k != 'hooks'}
    meta_auth = {k: v for k, v in auth_group.items() if k != 'hooks'}
    # 缺 matcher 的預設是全事件，不能當成「沒有設定所以可直接補」（R02）。
    # 其餘組層欄位也保守比較；同組自訂 handler 的語意不得隨骨架升級改變。
    clash = sorted(k for k in set(meta_now) | set(meta_auth)
                   if meta_now.get(k) != meta_auth.get(k))
    if foreign and clash:
        return None, (
            '%s 的「%s」那一組裡有專案自己的 handler（%s），而權威版要改這一組的 %s'
            '（%s → %s）——改下去會連專案那個 handler 的觸發條件一起換掉，不敢猜。'
            '請把專案自己的 handler 搬到另一組，或人工比對'
            % (event, '、'.join(sorted(key)),
               '、'.join(str(h.get('command', h))[:40] for h in foreign),
               '、'.join(clash),
               '、'.join(str(meta_now.get(k, '<未設定>')) for k in clash),
               '、'.join(str(meta_auth.get(k, '<未設定>')) for k in clash)))
    merged = dict(meta_now)
    merged.update(meta_auth)
    merged['hooks'] = ([copy.deepcopy(h) for h in auth_own]
                       + [copy.deepcopy(h) for h in foreign])
    return merged, None


def merge_wiring(authority, current):
    """權威版的骨架 hook 接線 ＋ 專案自己的其他設定。

    回傳 (新內容, 說明, 錯誤)。新內容為 None 且無錯誤＝結構上已經一致，不要動它
    （照寫會把格式差異變成假變更，那種雜訊會讓人不再看同步輸出）。
    """
    try:
        a = json.loads(authority)
    except Exception as e:
        return None, None, '權威版不是合法 JSON（範本被改壞了？）：%s' % e
    try:
        c = json.loads(current)
    except Exception as e:
        return None, None, '專案這份不是合法 JSON，不敢動——請人工比對：%s' % e
    if not isinstance(c, dict) or not isinstance(c.get('hooks', {}), dict):
        return None, None, '專案這份的結構不是預期的 {"hooks": {...}}，不敢動——請人工比對'

    # 僅提到腳本名、同名客製腳本或複合命令均不自動認領，也不另補可能重複的 hook。
    # 回 conflict 保持整份零寫入，讓人明確決定如何拆開（R01）。
    for event, groups in c.get('hooks', {}).items():
        if not isinstance(groups, list):
            return None, None, event + ' 的分組不是陣列，不敢動'
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get('hooks', []), list):
                return None, None, event + ' 的 hook 分組格式不合法，不敢動'
            for handler in group.get('hooks', []):
                if not isinstance(handler, dict):
                    return None, None, event + ' 的 handler 不是物件，不敢動'
                mentions = any(s in str(handler.get(k, '')) for s in OWNED_SCRIPTS
                               for k in ('command', 'commandWindows'))
                if mentions and not handler_scripts(handler):
                    return None, None, event + ' 有提到骨架腳本但無法確認所有權的命令，請人工比對；未改任何接線'

    want = copy.deepcopy(c)
    hooks = want.setdefault('hooks', {})
    repaired = []
    for event, groups in a.get('hooks', {}).items():
        cur = hooks.get(event)
        cur = list(cur) if isinstance(cur, list) else []
        used = set()
        for g in groups:
            key = scripts_in(g)
            if not key:
                continue                      # 不指向骨架腳本的組，骨架不插手
            at = [i for i, x in enumerate(cur)
                  if i not in used and scripts_in(x) == key]
            if len(at) > 1:
                return None, None, (
                    '專案的 %s 有 %d 組都指向「%s」，不敢猜要更新哪一組——'
                    '請人工比對後只留一組' % (event, len(at), '、'.join(sorted(key))))
            if not at:
                cur.append(copy.deepcopy(g))
                used.add(len(cur) - 1)
                repaired.append('補回 %s 的接線' % '、'.join(sorted(key)))
                continue
            merged, err = merge_group(g, cur[at[0]], event, key)
            if err:
                return None, None, err
            cur[at[0]] = merged
            used.add(at[0])
        # 還指向骨架腳本、卻沒有任何權威組認領的組：分組方式跟權威版不一樣。
        # 舊版會在後面另外 append 一組，於是同一支腳本掛兩次（開場印兩遍、防呆跑兩次）。
        orphan = [x for i, x in enumerate(cur) if i not in used and scripts_in(x)]
        if orphan:
            return None, None, (
                '專案的 %s 有 %d 組指向骨架腳本、但分組方式跟權威版不同（%s）——'
                '直接補一組會讓同一支腳本掛兩次，整組換掉又會動到不屬於骨架的東西。'
                '請人工比對' % (event, len(orphan),
                             '；'.join('、'.join(sorted(scripts_in(x))) for x in orphan)))
        hooks[event] = cur

    # 權限的禁止清單（共用規則 6、7 交給工具擋的部分）：範本的每一條都要在，專案自己加的禁止
    # 與允許原樣保留。只補不刪：分不出專案那份多出來的是專案自己加的、還是範本已拿掉的舊條目。
    auth_deny = a.get('permissions', {}).get('deny', []) if isinstance(a.get('permissions'), dict) else []
    if auth_deny:
        perms = want.setdefault('permissions', {})
        if not isinstance(perms, dict) or not isinstance(perms.setdefault('deny', []), list):
            return None, None, '專案這份的 permissions 或 permissions.deny 格式不是預期的物件／陣列，不敢動——請人工比對'
        missing = [rule for rule in auth_deny if rule not in perms['deny']]
        if missing:
            perms['deny'].extend(missing)
            repaired.append('補上 %d 條權限禁止規則' % len(missing))

    if want == c:
        return None, None, None
    note = '；'.join(repaired) if repaired else '換成權威版接線，專案其他設定原樣保留'
    return json.dumps(want, ensure_ascii=False, indent=2) + '\n', note, None


def report_update(project, out=print):
    """寫入已完成。檢查的結束碼只決定第二項判定。"""
    out('更新：通過')
    if not (project / SURGICAL).is_file():
        out('制度檢查：未驗證（缺少 %s）' % SURGICAL)
        return
    try:
        result = subprocess.run([sys.executable, '-I', '-X', 'utf8', SURGICAL, '--quiet'],
                                cwd=project, capture_output=True, encoding='utf-8', errors='replace')
    except OSError as exc:
        out('制度檢查：未驗證（%s）' % exc)
        return
    for line in (result.stdout + result.stderr).splitlines():
        out('  ' + line)
    verdict = {0: '通過', 2: '未達成'}.get(result.returncode, '未驗證')
    out('制度檢查：%s（exit %d）' % (verdict, result.returncode))


def document_lines(text):
    """保留行號，忽略 Markdown 圍欄裡的範例。"""
    lines, fence = [], ''
    for line in text.split('\n'):
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ''
            lines.append('')
        elif match := re.match(r'^ {0,3}(`{3,}|~{3,})', line):
            fence = match[1]
            lines.append('')
        else:
            lines.append(line.rstrip())
    return lines


def repair_headings(authority, text, rel, plan):
    """由範本取標題。只用有唯一位置的範本原文或產生區段作錨點。"""
    notes = []
    source = document_lines(authority)
    levels = ('## ', '### ') if rel == 'AGENTS.md' else ('## ',)
    headings = [line for line in source if line.startswith(levels)]
    for head in headings:
        lines = document_lines(text)
        if head in lines or (head == '## 開發與驗證' and '## 成果在哪、怎麼確認' in lines):
            continue
        if rel == 'HANDOFF.md' and any(line.startswith(head + '（') for line in lines):
            continue
        # 自訂同層標題可能就是改名後的原節。不能另立一節切走原文。
        unknown = [l for l in lines if l.startswith(levels) and l not in headings]
        start = source.index(head) + 1
        anchor = next((l for l in source[start:] if l), '')
        previous = headings[headings.index(head) - 1] if head != headings[0] else None
        if (not unknown and (previous is None or previous in lines)
                and len(anchor) >= 8 and not anchor.startswith(('#', '- **'))
                and lines.count(anchor) == source.count(anchor) == 1):
            at = lines.index(anchor)
            if previous != next((l for l in reversed(lines[:at]) if l.startswith(levels)), None):
                plan.msgs.append('  MIGRATE %s：缺「%s」，請確認段落順序' % (rel, head))
                continue
            raw = text.split('\n')
            raw[at:at] = [head, '']
            text = '\n'.join(raw)
            notes.append('補上「%s」' % head)
        else:
            plan.msgs.append('  MIGRATE %s：缺「%s」，請確認名稱與原文歸屬' % (rel, head))
    return text, notes


def repair_roadmap_columns(text):
    """把 v3 路線圖項目表的舊欄名「誰」改成 v4 的「誰能動」（通則 3：依對照改舊名）。"""
    visible = document_lines(text)
    start = next((i for i, l in enumerate(visible) if l == '## 項目'), None)
    if start is None:
        return text, []
    raw = text.split('\n')
    changed = False
    for i in range(start + 1, len(raw)):
        if visible[i].startswith('## '):
            break
        line = visible[i].strip()
        if '|' not in line:
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if {'ID', '項目', '狀態', '相依', '優先', '誰'} <= set(cells) and '誰能動' not in cells:
            raw[i] = re.sub(r'(\|\s*)誰(\s*\|)', r'\1誰能動\2', raw[i], count=1)
            changed = True
    return ('\n'.join(raw), ['項目表欄名「誰」改「誰能動」']) if changed else (text, [])


def ensure_busy_field(text):
    """在「Git 狀態」那節補上「工作中」欄位。已經有就不動。"""
    visible = document_lines(text)
    if any(l.startswith('- **工作中**') for l in visible) or visible.count('## Git 狀態') != 1:
        return None
    lines = text.split('\n')
    git = visible.index('## Git 狀態')
    end = next((k for k in range(git + 1, len(lines)) if visible[k].startswith('## ')), len(lines))
    fields = [k for k in range(git + 1, end) if visible[k].startswith('- **')]
    if len(fields) != 1 or not visible[fields[0]].startswith('- **工作分支**：'):
        return None
    at = fields[0]
    lines.insert(at + 1, BUSY_FIELD)
    return '\n'.join(lines)


def ensure_handoff_v4(text):
    """v4 的交接欄位：改舊欄位名，補「驗證指令」欄位與「## repo 外成果」一節。內容不動。

    回傳 (新內容或 None, 註記)。驗證指令只沿用單一明確的指令，舊範本空位用預設；
    repo 外成果補的是「未填」，不替專案說「無」——有沒有要下一棒交棒時照實寫。
    """
    notes = []
    lines = text.split('\n')
    visible = document_lines(text)
    legacy = '## 服務查證與期望快照' in visible

    def matches(line, key):
        if key.endswith('分支：'):
            return line.startswith('- Repo：') and key in line
        return line == key or line.startswith((key + '：', key + '（'))

    for old, new in HANDOFF_RENAMES:
        hits = [k for k, line in enumerate(visible) if matches(line, old)]
        if len(hits) == 1 and not any(matches(line, new) for line in visible):
            at = hits[0]
            lines[at] = lines[at].replace(old, new, 1)
            notes.append('「%s」改名「%s」' % (old.strip('-*# ：'), new.strip('-*# ：')))
    visible = document_lines('\n'.join(lines))
    head = next((k for k, l in enumerate(visible) if l == '## 專案驗證與期望快照'), None)
    if (head is not None and visible.count('## 專案驗證與期望快照') == 1
            and not any(l.startswith('- **驗證指令**') for l in visible)):
        end = next((k for k in range(head + 1, len(lines)) if visible[k].startswith('## ')), len(lines))
        body = visible[head + 1:end]
        commands = [l.split('`')[1] for l in body if l.startswith('`') and l.count('`') >= 2]
        if (len(commands) > 1 or any(l.startswith('- **') for l in body)
                or (not commands and any(l and not l.startswith(('- 期望快照：', '<')) for l in body))):
            return ('\n'.join(lines) if notes else None), notes
        found = commands[0] if commands else None
        field = VERIFY_FIELD % ('`%s`' % found if found else DEFAULT_VERIFY)
        at = head + 2 if head + 1 < len(lines) and lines[head + 1] == '' else head + 1
        lines.insert(at, field)
        notes.append('補上「驗證指令」欄位')
    # 只有已知舊版且前節確實只有「無」時，才能認定原本沒有這一節。
    if (legacy and not any(l.startswith('## repo 外成果') for l in visible)
            and visible.count('## 地雷與注意事項') == 1 and head is not None and
            [l for l in visible[visible.index('## 地雷與注意事項') + 1:head] if l] == ['- 無。']):
        lines[head:head] = OUTSIDE_SECTION
        notes.append('補上「## repo 外成果」一節')
    return ('\n'.join(lines) if notes else None), notes


def ensure_progress_heading(text):
    """「## 已完成」改名「## 目前進度」，標題後面的註記保留，內容不動。已經是新名就不動。

    範本的 check_system.py 要求「目前進度」；不改名，已部署專案一同步就被擋。
    內容等該專案下次交棒時照 B6 整份重寫。
    """
    lines = text.split('\n')
    visible = document_lines(text)
    old = [k for k, l in enumerate(visible) if l == '## 已完成' or l.startswith('## 已完成（')]
    if len(old) != 1 or any(l.startswith('## 目前進度') for l in visible):
        return None
    for k in old:
        lines[k] = '## 目前進度' + lines[k][len('## 已完成'):]
    return '\n'.join(lines)


def region_marks(rel, name):
    """這個檔裡某個區段的 (開始標記前綴, 結束標記)。開始標記後面接 `source:` 版本標記。"""
    if rel.endswith('.md'):
        return '<!-- %s開始' % name, '<!-- %s結束 -->' % name
    return '# %s開始' % name, '# %s結束' % name


def region_span(text, start, end):
    """回傳 (起點, 終點) 或 None（沒有標記）；標記不成對、重複或順序反了就丟 ValueError。

    起點是開始標記那一行的行首，終點是結束標記那一行的行尾（不含換行）。
    """
    starts, ends = text.count(start), text.count(end)
    if starts == 0 and ends == 0:
        return None
    if starts != 1 or ends != 1:
        raise ValueError('%s 開始標記 %d 個、結束標記 %d 個，各要剛好 1 個'
                         % (start.split('開始')[0].lstrip('<!- #'), starts, ends))
    a = text.rfind('\n', 0, text.index(start)) + 1
    b = text.index(end) + len(end)
    if b <= a:
        raise ValueError('%s 結束標記在開始標記前面' % start.split('開始')[0].lstrip('<!- #'))
    return a, b


def merge_region(authority, current, rel, name, insert):
    """一個產生的區段：回傳 (新內容或 None, 說明, 錯誤)。標記外原樣保留。

    None 的新內容表示不必寫（已是權威版）。權威版沒有標記或裡面還有佔位符就是錯誤，
    不是「跳過」：那表示範本壞了，整段發下去會把專案的內容換成半成品。
    """
    start, end = region_marks(rel, name)
    try:
        span = region_span(authority, start, end)
    except ValueError as e:
        return None, None, '權威版 ' + str(e)
    if span is None:
        return None, None, '權威版 %s 沒有「%s」的標記' % (rel, name)
    block = authority[span[0]:span[1]]
    if '{{' in block:
        return None, None, '權威版「%s」裡有佔位符，不能原樣發出去' % name
    try:
        mine = region_span(current, start, end)
    except ValueError as e:
        return None, None, str(e) + '；先人工修好標記再同步'
    if mine is not None:
        if current[mine[0]:mine[1]] == block:
            return None, None, None
        return current[:mine[0]] + block + current[mine[1]:], '換成權威版「%s」，標記外原樣保留' % name, None
    lines = current.split('\n')
    heading = authority[:span[0]].rstrip().split('\n')[-1]
    visible = document_lines(current)
    if heading.startswith(('## ', '### ')) and visible.count(heading) == 1:
        at = visible.index(heading) + 1
        lines[at:at] = ['', block, '']
        return '\n'.join(lines), '補上「%s」（原標題下）' % name, None
    at = None if insert == 'end' else next(
        (k for k, l in enumerate(lines) if l.startswith('## ')), None)
    if at is None:
        tail = '' if current.endswith('\n') else '\n'
        where = '檔尾' if insert == 'end' else '檔尾；找不到「## 」標題'
        return current + tail + '\n' + block + '\n', '補上「%s」（%s）' % (name, where), None
    lines[at:at] = block.split('\n') + ['']
    return '\n'.join(lines), '補上「%s」（插在第一個「## 」標題前）' % name, None


def shared_block(text):
    """AGENTS.md 共用制度那一段的範圍；其他區段用 region_span。"""
    return region_span(text, SHARED_START, SHARED_END)


def merge_shared_section(authority, current):
    """AGENTS.md 的共用制度：區段機制的其中一個，排在 skill 之前寫（見 sync_shared_section）。"""
    return merge_region(authority, current, 'AGENTS.md', SHARED_REGION, 'before-first-h2')


def legacy_rule_sections(text):
    """共用制度以外、還沒搬進「### 專用規則」的舊規則（v3 Q58）：「## 鐵律」段落標題，
    以及 Q56 版緊接在結束標記後、接著共用規則編號的清單。"""
    span = shared_block(text)
    outside = text if span is None else text[:span[0]] + text[span[1]:]
    found = [l.strip() for l in outside.split('\n') if l.startswith(LEGACY_RULES_HEADING)]
    if span is not None:
        after = text[span[1]:].lstrip('\n')
        if after[:1].isdigit() and after.split('\n', 1)[0].split('. ', 1)[0].isdigit():
            found.append('結束標記後接著共用規則編號的清單')
    return found


def legacy_handoff_sections(text):
    """共用制度以外、舊版範本留下的交接段落標題。"""
    span = shared_block(text)
    outside = text if span is None else text[:span[0]] + text[span[1]:]
    return [l.strip() for l in outside.split('\n')
            if any(l.startswith(h) for h in LEGACY_HANDOFF_HEADINGS)]


class Plan:
    """一個同步目標的計畫：要改哪些檔、算不出來的有哪些。

    2026-11-02 加（查核報告 F03）。舊版邊算邊寫：`WHOLE` 那一圈在任何 JSON 驗證之前，
    所以一份壞掉的接線會在「已經覆蓋掉好幾個檔之後」才被發現；而 `FAIL` 只進訊息列、
    不影響 `changed` 也不影響結束碼，於是同步失敗一半照樣回 exit 0，最後還印
    「全部都已經是 v… 」。先算完、驗完、再寫，是這兩件事唯一的共同修法。
    """

    def __init__(self):
        self.msgs = []
        self.errors = []
        self.writes = []                      # [(path, text, rel)]
        self.moves = []                       # [(舊 path, 新 path, 說明)]
        self.removes = []                     # [(path, rel)]：搬走後舊位置沒改過的檔
        self.skips = []                       # [rel]：專案沒有，沒更新也沒比對

    def ok(self, rel):
        self.msgs.append('  ok     %s' % rel)

    def skip(self, rel, why):
        self.msgs.append('  skip   %s（%s）' % (rel, why))
        self.skips.append(rel)

    def fail(self, rel, why):
        self.msgs.append('  FAIL   %s：%s' % (rel, why))
        self.errors.append('%s：%s' % (rel, why))

    def update(self, path, rel, text, note=None):
        self.msgs.append('  UPDATE %s%s' % (rel, ('（%s）' % note) if note else ''))
        self.writes.append((path, text, rel))

    def move(self, old, new, rel, new_rel=None):
        self.msgs.append('  MOVE   %s → %s（內容原樣搬過去）' % (rel, new_rel or new.name))
        self.moves.append((old, new, rel))

    def remove(self, path, rel, new_rel):
        self.msgs.append('  REMOVE %s（已搬到 %s；內容跟歷來發布的版本相同，沒改過）' % (rel, new_rel))
        self.removes.append((path, rel))

    @property
    def changed(self):
        return len(self.writes) + len(self.moves) + len(self.removes)

    def pending(self, done):
        """apply_plan 停下時還沒套用的（含失敗的那一個），照它套用的順序：搬、寫、刪。"""
        order = ([rel for _, _, rel in self.moves] + [rel for _, _, rel in self.writes]
                 + [rel + '（刪除）' for _, rel in self.removes])
        return order[len(done):]


def apply_plan(plan):
    """逐檔原子替換，回傳 (已套用的 rel, 失敗的 (rel, 原因) 或 None)。

    先寫同目錄的暫存檔再 `os.replace`：中途斷掉也不會留下半個檔（半個 JSON 接線
    比舊的接線更糟——它會讓整份設定失效，而那是靜默的）。一旦失敗就停，已經套用的
    必須講出來，否則人不知道這個專案現在是什麼狀態。
    """
    done = []
    # 搬檔排在寫檔之前：區段與欄位的更新算在新路徑上，搬失敗就整個停住，不會在新舊兩個
    # 位置各留一份。用 os.replace 搬，不呼叫 git：專案的工作樹可能有別人未提交的變更，
    # 動 index 不是本工具的事（commit 歸交接程序的 B7）。
    for old, new, rel in plan.moves:
        try:
            new.parent.mkdir(parents=True, exist_ok=True)
            os.replace(old, new)
            done.append('%s → %s' % (rel, new.name))
        except OSError as e:
            return done, (rel, str(e))
    for path, text, rel in plan.writes:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + '.sync-tmp')
            write(tmp, text)
            # 2026-11-03：replace 換的是 inode；新暫存檔不會繼承原檔的 x bit。
            # 複製失敗須在替換前停止，否則 hook 內容升級了卻無法直接執行。
            if path.exists():
                shutil.copymode(path, tmp)
            os.replace(tmp, path)
            done.append(rel)
        except OSError as e:
            return done, (rel, str(e))
    # 刪舊位置排在最後：新位置都寫好了才刪，中途失敗時舊的還在、照舊能用。
    for path, rel in plan.removes:
        try:
            os.remove(path)
            done.append(rel + '（刪除）')
        except OSError as e:
            return done, (rel, str(e))
        try:
            path.parent.rmdir()              # 只在變成空目錄時成功
        except OSError:
            pass
    return done, None


def sync_wiring(project, gen, rels, plan):
    for rel in rels:
        dst, src = project / rel, gen / rel
        cur = read(dst)
        if cur is None:
            plan.skip(rel, '這個專案沒有這個檔')
            continue
        new, note, err = merge_wiring(read(src), cur)
        if err:
            plan.fail(rel, err)
        elif new is None:
            plan.ok(rel)
        else:
            plan.update(dst, rel, new, note)


def sync_shared_section(project, gen, plan):
    """AGENTS.md 共用制度。排在 skill 之前寫：新 skill 指向這一節，不能先有指標後有內容。"""
    rel = 'AGENTS.md'
    cur = read(project / rel)
    if cur is None:
        plan.skip(rel, '不存在')
        return
    new = sync_region_file(project, gen, plan, rel)
    if new is None:
        return
    legacy = legacy_handoff_sections(new)
    if legacy:
        plan.msgs.append('  MIGRATE AGENTS.md：標記外還有舊交接段落 %s，可能跟共用制度重疊或矛盾；'
                         '同步不刪，要人工比對' % '、'.join('「%s」' % h for h in legacy))
    rules = legacy_rule_sections(new)
    if rules:
        plan.msgs.append('  MIGRATE AGENTS.md：標記外還有 %s；專案自己的規則改放在結束標記後'
                         '「## 專案專用」的「### 專用規則」、從 1 編號（v3 Q58），同步不改寫，要人工搬並跟共用規則去重'
                         % '、'.join('「%s」' % h for h in rules))


def project_read(project, plan, rel):
    """讀專案的這一份，把同一輪還沒套用的搬檔算進去：舊位置的內容就是新路徑的現況。

    不這樣做的話，改名那一輪的區段與設定區更新會因為「新路徑還不存在」而整批跳過，
    要再跑一次同步才補上——而那一次沒有任何提示會說它漏了什麼。
    """
    target = project / rel
    for old, new, _ in plan.moves:
        if new == target:
            return read(old)
    return read(target)


def sync_moves(project, plan):
    """版本更替表：把舊檔名、舊位置搬到新的（D16）。排在所有更新之前。

    新舊都有檔就不搬：那表示專案已經有一份新的，舊的是殘留還是另一份內容只有人分得出來。
    兩邊都沒有就跳過——本工具不做補裝。
    """
    for old_rel, new_rel in MOVES:
        old_path, new_path = project / old_rel, project / new_rel
        if not old_path.is_file():
            continue
        if new_path.exists():
            plan.msgs.append('  MIGRATE %s：已經有 %s，兩份都在，同步不搬也不刪；'
                             '請人工合併後刪掉舊的' % (old_rel, new_rel))
            continue
        plan.move(old_path, new_path, old_rel, new_rel)


def owned_digest(rel, text):
    """更新時會整段換掉的部分的雜湊（前 16 碼）：整份檔、check_system.py 的程式區、產生的區段。

    安裝與更新把它記進答案檔，下次更新比對，才分得出專案有沒有就地改過（2026-12-22）。
    這個檔沒有這種部分、或標記壞了切不開，回傳 None。
    """
    if rel in WHOLE:
        part = text
    elif rel == SURGICAL:
        parts = split_settings(text, require_end=False)
        if parts is None:
            return None
        part = '\n'.join(parts[0] + parts[2])
    else:
        blocks = []
        for name, _ in REGIONS.get(rel, ()):
            try:
                span = region_span(text, *region_marks(rel, name))
            except ValueError:
                return None
            if span is not None:
                blocks.append(text[span[0]:span[1]])
        if not blocks:
            return None
        part = '\n'.join(blocks)
    return hashlib.sha256(part.encode('utf-8')).hexdigest()[:16]


def merge_all_regions(authority, current, rel):
    """這個檔宣告的每個區段逐一換。回傳 (新內容, 說明清單, 錯誤)；新內容等於 current 表示不必寫。"""
    text, notes = current, []
    for name, insert in REGIONS.get(rel, ()):
        new, note, err = merge_region(authority, text, rel, name, insert)
        if err:
            return None, notes, err
        if new is not None:
            text = new
            notes.append(note)
    return text, notes, None


def sync_region_file(project, gen, plan, rel):
    """一個有產生區段的部署文件。"""
    cur = project_read(project, plan, rel)
    if cur is None:
        if rel == 'docs/doc-guide.md' and (project / 'AGENTS.md').is_file():
            seeded = (read(gen / rel) or '').replace('{{' + 'TODAY}}', datetime.date.today().isoformat())
            plan.update(project / rel, rel, seeded, '依範本建立初稿（專案文件節留空，請補填）')
            return seeded
        plan.skip(rel, '這個專案沒有這個檔')
        return None
    authority = read(gen / rel) or ''
    text, notes, err = merge_all_regions(authority, cur, rel)
    if err:
        plan.fail(rel, err)
        return None
    if rel.endswith('.md'):
        text, repairs = repair_headings(authority, text, rel, plan)
        notes.extend(repairs)
    if rel == 'docs/roadmap.md':
        text, col_notes = repair_roadmap_columns(text)
        notes.extend(col_notes)
    if text == cur:
        plan.ok('%s（%s已是權威版）' % (rel, '、'.join('「%s」' % n for n, _ in REGIONS[rel])))
        return cur
    plan.update(project / rel, rel, text, '、'.join(notes))
    return text


def sync_regions(project, gen, plan):
    """AGENTS.md 以外、有產生區段的部署文件（owners.json 的 regions）。

    AGENTS.md 另有自己的一步（sync_shared_section）：它要排在 skill 入口之前寫，而且標記外
    還要列舊規則的 MIGRATE。其餘的檔沒有這些順序要求，一律照 owners.json 的宣告逐段換。
    """
    for rel in REGIONS:
        if rel == 'AGENTS.md':
            continue
        sync_region_file(project, gen, plan, rel)


def sync(project, gen, codex_only=False):
    """算出這個目標要改什麼，**不寫任何檔**。回傳 Plan；寫入是 apply_plan 的事。"""
    plan = Plan()
    if not codex_only:
        sync_moves(project, plan)
        core = read(project / SKILL_ENTRY) or read(project / LEGACY_SKILL) or ''
        target = read(gen / SKILL_ENTRY) or ''
        def source(text):
            return next((s.strip() for s in text.splitlines() if '<!-- source:' in s), '無版本標記')
        plan.msgs.append('  核心版本：%s → %s' % (source(core), source(target)))
        protocol = read(project / 'docs/ai-notes/handover-protocol.md')
        # 2026-11-17（v3 Q41）起不再部署這一份；已部署的舊實例不改寫也不刪，只提示人工遷移。
        if protocol is not None:
            plan.msgs.append('  MIGRATE docs/ai-notes/handover-protocol.md：已不在範本（v3 Q41），不改寫也不刪；'
                             '專案 override 搬進 AGENTS.md 的規則後由使用者決定刪不刪，程序細節以新 skill 核心為準')
        # 2026-11-17：本專案明確不支援 Gemini，範本不再產出 GEMINI.md；已部署的那一份是
        # 專案自己的檔（原本就是 seed），不改寫也不刪，只提示。
        if (project / 'GEMINI.md').exists():
            plan.msgs.append('  MIGRATE GEMINI.md：已不在範本（本專案不支援 Gemini），不改寫也不刪；刪不刪由使用者決定')
        sync_shared_section(project, gen, plan)
        sync_regions(project, gen, plan)

    if (codex_only and (project / LEGACY_HOOKS / 'git-freshness.sh').is_file()
            and not (project / '.bootstrap/hooks/git-freshness.sh').is_file()):
        plan.fail(CODEX_WIRING, '共用 hook 還在舊位置 %s，先做一次完整同步（不加 --codex-only）' % LEGACY_HOOKS)
        return plan
    has_skill = (project / SKILL_ENTRY).is_file() or (project / LEGACY_SKILL).is_file()
    moved_to = {new: old for old, new, _ in RETIRED}
    for rel in WHOLE:
        if codex_only and rel not in (CODEX_LAUNCHER, CODEX_RULES):
            continue
        dst, src = project / rel, gen / rel
        cur = read(dst)
        if cur is None:
            # 模式檔是 2026-11-10 才有的：專案有入口就補上，不能因為「原本沒有」而跳過，
            # 否則新入口會指向五個不存在的檔。
            adds_part = rel in SKILL_PARTS + (SKILL_ENTRY,) and has_skill
            # 搬到新位置的檔：舊位置有就在新位置補上（舊的之後照 RETIRED 處理）。
            adds_moved = rel in moved_to and (project / moved_to[rel]).is_file()
            adds_launcher = rel in (CODEX_LAUNCHER, CODEX_RULES) and (project / CODEX_WIRING).exists()
            adds_ag = rel in (AG_WIRING, AG_WRAPPER) and all(
                (project / '.bootstrap/hooks' / name).is_file() or (project / LEGACY_HOOKS / name).is_file()
                for name in BASE_SCRIPTS)
            # F57（2026-12-18）：有 handoff skill 的已部署專案升級時一併補齊 self-check。
            adds_self_check = rel in SELF_CHECK and has_skill
            adds_program = rel in (HANDOFF_PROGRAM, *TURN_FILES) and has_skill
            if not (adds_part or adds_moved or adds_launcher or adds_ag or adds_self_check or adds_program):
                plan.skip(rel, '這個專案沒有這個檔')
                continue
        new = read(src)
        if (rel == AG_WIRING and cur is not None and cur != new
                and hashlib.sha256(cur.replace('\r\n', '\n').encode('utf-8')).hexdigest()
                not in REPLACEABLE.get(rel, ())):
            # JSON 沒有 source 標記，不能假定同名檔由範本擁有。
            rel += '.bootstrap-new'
            dst = project / rel
            plan.msgs.append('  REVIEW 保留 .agents/hooks.json，請比對 ' + rel)
            cur = read(dst)
            if cur is not None and cur != new:
                plan.fail(rel, '已有不同的待合併內容')
                continue
        if cur == new:
            plan.ok(rel)
        else:
            plan.update(dst, rel, new)

    if not codex_only:
        # 搬走的舊位置（Q138）：內容是歷來發布過的版本就刪，改過的留著交給人。
        for old_rel, new_rel, digests in RETIRED:
            text = read(project / old_rel)
            if text is None:
                continue
            if hashlib.sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest() in digests:
                plan.remove(project / old_rel, old_rel, new_rel)
            else:
                plan.msgs.append('  MIGRATE %s：已搬到 %s；舊位置這份跟歷來發布的版本都不同（改過），同步不刪，'
                                 '請人工比對後處理' % (old_rel, new_rel))
        retired_names = {pathlib.PurePosixPath(old).name for old, _, _ in RETIRED if old.startswith(LEGACY_SKILL_DIR)}
        for folder, known in ((SKILL_DIR, {pathlib.PurePosixPath(rel).name for rel in SKILL_PARTS + (SKILL_ENTRY,)}),
                              (LEGACY_SKILL_DIR, retired_names | {'SKILL.md'})):
            if not (project / folder).is_dir():
                continue
            for extra in sorted(p.name for p in (project / folder).iterdir()
                                if p.name not in known and not p.name.endswith('.sync-tmp')):
                plan.msgs.append('  EXTRA  %s%s（骨架不認得的檔，同步不會動它；確認是不是舊版留下或專案就地加的）'
                                 % (folder, extra))

    if codex_only:
        sync_wiring(project, gen, (CODEX_WIRING,), plan)
        return plan

    dst, src = project / SURGICAL, gen / SURGICAL
    cur = project_read(project, plan, SURGICAL)
    if cur is None:
        plan.skip(SURGICAL, '這個專案沒有這個檔')
    else:
        merged, err = merge_check_system(read(src), cur)
        if err:
            plan.fail(SURGICAL, err)
        elif merged == cur:
            plan.ok(SURGICAL)
        else:
            plan.update(dst, SURGICAL, merged, '保留專案設定區塊')

    sync_wiring(project, gen, WIRING, plan)

    h = project / 'HANDOFF.md'
    cur = read(h)
    if cur is None:
        plan.skip('HANDOFF.md', '不存在')
    else:
        authority = read(gen / 'HANDOFF.md') or ''
        new, notes = ensure_handoff_v4(cur)
        text = new or cur
        renamed = ensure_progress_heading(text)
        if renamed is not None:
            text = renamed
            notes.append('「## 已完成」改名「## 目前進度」')
        text, repairs = repair_headings(authority, text, 'HANDOFF.md', plan)
        notes.extend(repairs)
        busy = ensure_busy_field(text)
        if busy is not None:
            text = busy
            notes.append('補上「工作中」欄位')
        for field in re.findall(r'^- \*\*([^*]+)\*\*：', authority, re.M):
            if not any(l.startswith('- **%s**：' % field) for l in document_lines(text)):
                plan.msgs.append('  MIGRATE HANDOFF.md：缺「%s」，請確認欄位名稱與內容' % field)
        if text != cur:
            plan.update(h, 'HANDOFF.md', text, '、'.join(notes))
        else:
            plan.ok('HANDOFF.md（無自動修改）')

    return plan


def git_output(project, *args):
    r = subprocess.run(['git', '-C', str(project), *args], capture_output=True,
                       encoding='utf-8', errors='replace')
    if r.returncode:
        raise ValueError('Git 查詢失敗：' + r.stderr.strip())
    return r.stdout.strip()


def target_reason(project):
    if not (project / '.claude/skills/handoff/SKILL.md').is_file():
        return '沒有 handoff skill'
    try:
        top = pathlib.Path(git_output(project, 'rev-parse', '--show-toplevel')).resolve()
        if top != project.resolve():
            return '不是 repo 根目錄'
        gd = pathlib.Path(git_output(project, 'rev-parse', '--absolute-git-dir')).resolve()
        common = pathlib.Path(git_output(project, 'rev-parse', '--git-common-dir'))
        common = (project / common).resolve() if not common.is_absolute() else common.resolve()
        if gd != common:
            return 'Git linked worktree，等待主 checkout 同步'
    except ValueError as e:
        return str(e)
    return None


def discover_decisions(roots=None, excludes=()):
    """只掃明列 root 下一層；每個候選都說明納入／排除原因，不猜專案是否已完結。"""
    decisions, seen = [], set()
    for root in (ROOTS if roots is None else roots):
        if not root.is_dir():
            decisions.append((root, '掃描根目錄不存在'))
            continue
        for p in sorted(root.iterdir()):
            if not p.is_dir() or p.resolve() in seen:
                continue
            p = p.resolve()
            seen.add(p)
            why = '明確排除' if str(p) in excludes or p.name in excludes else target_reason(p)
            decisions.append((p, why))
    return decisions


def discover():
    return [p for p, reason in discover_decisions() if reason is None]


def inventory_decisions(path):
    """私人清單不進權威 repo；相對路徑以清單所在目錄為基準。"""
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list) or not data:
        raise ValueError('inventory 必須是非空陣列')
    out, seen = [], set()
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str) or item.get('status') not in ('active', 'archived'):
            raise ValueError('inventory 每列須有 path 與 status（active／archived）')
        p = pathlib.Path(item['path'])
        p = (path.parent / p).resolve() if not p.is_absolute() else p.resolve()
        if p in seen:
            raise ValueError('inventory 路徑重複：' + str(p))
        seen.add(p)
        reason = 'inventory 已完結' if item['status'] == 'archived' else target_reason(p)
        if item['status'] == 'active' and reason:
            reason = 'inventory active 無法處理：' + reason
        out.append((p, reason))
    return out


_published = None


def shared_digest(rel, text):
    if rel == SURGICAL:
        parts = split_settings(text, require_end=False)
        if parts is None:
            raise ValueError('check_system.py 共用程式區無法辨識')
        text = '\n'.join(parts[0] + parts[2])
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def embedded_templates(text):
    """bootstrap.py 裡 `TEMPLATES['路徑'] = '內容'` 的每一行；讀不出來就是空的。"""
    import ast
    found = {}
    try:
        tree = ast.parse(text or '')
    except SyntaxError:
        return found
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Subscript)
                and isinstance(node.targets[0].value, ast.Name) and node.targets[0].value.id == 'TEMPLATES'):
            try:
                key = ast.literal_eval(node.targets[0].slice)
                found[key] = ast.literal_eval(node.value)
            except ValueError:
                continue
    return found


def published_hashes(gen):
    """共用整份覆蓋檔的已發布內容；缺歷史時保守拒絕，不能把未知客製當舊版。"""
    global _published
    if _published is None:
        _published = {rel: set() for rel in WHOLE + (SURGICAL,)}
        remember(gen, _published)
        for rel, digests in history_published().items():
            _published[rel].update(digests)
    return _published


def remember(folder, into):
    for rel in WHOLE + (SURGICAL,):
        text = read(folder / rel)
        if text is not None:
            try:
                into[rel].add(shared_digest(rel, text))
            except ValueError:
                pass  # 舊版無法辨識的區塊不列為可信來源。


PUBLISHED_CACHE = 'sync-published-cache.json'


def history_published():
    """歷史上發布過的各版內容的雜湊。

    它只隨 Git 歷史與本程式而變，算一次要讀上百個舊版（約 1.7 秒），所以存在本機 .git/ 重用（2026-12-10）：
    鍵是那兩份檔的 commit 清單加上本程式全文，歷史或程式一變就重算；讀寫失敗就照算、不擋同步。"""
    found = {rel: set() for rel in WHOLE + (SURGICAL,)}
    try:
        material = (git_output(ROOT, 'log', '--format=%H', '--', 'PROJECT-BOOTSTRAP.md') + '\n--\n'
                    + git_output(ROOT, 'log', '--format=%H', '--', 'bootstrap.py') + '\n--\n')
        key = hashlib.sha256(material.encode('utf-8') + pathlib.Path(__file__).read_bytes()).hexdigest()
        base = pathlib.Path(git_output(ROOT, 'rev-parse', '--git-common-dir'))
        cache = (base if base.is_absolute() else ROOT / base) / PUBLISHED_CACHE
    except (ValueError, OSError):
        key = cache = None
    if cache is not None:
        try:
            data = json.loads(cache.read_text(encoding='utf-8'))
            if data.get('key') == key and set(data['digests']) == set(found):
                return {rel: set(values) for rel, values in data['digests'].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    # 已發布過的版本：2026-11-18 前在 PROJECT-BOOTSTRAP.md 的歷史，之後在 bootstrap.py
    # 內嵌的範本（v3 Q49、Q50）。刪檔的那個 commit 讀不到檔，跳過。
    history = git_output(ROOT, 'log', '--format=%H', '--', 'PROJECT-BOOTSTRAP.md')
    with tempfile.TemporaryDirectory(prefix='bootstrap-history-') as td:
        folder = pathlib.Path(td)
        for sha in history.splitlines():
            try:
                text = git_output(ROOT, 'show', sha + ':PROJECT-BOOTSTRAP.md')
            except ValueError:
                continue
            if text:
                shutil.rmtree(folder, ignore_errors=True)
                extract(folder, text + '\n')
                remember(folder, found)
        for sha in git_output(ROOT, 'log', '--format=%H', '--', 'bootstrap.py').splitlines():
            try:
                text = git_output(ROOT, 'show', sha + ':bootstrap.py')
            except ValueError:
                continue
            for rel, body in embedded_templates(text).items():
                if rel in found:
                    try:
                        found[rel].add(shared_digest(rel, body))
                    except ValueError:
                        pass
    if cache is not None:
        try:  # 先寫暫存檔再換名：同時跑的幾個行程不會讀到寫一半的檔。
            part = cache.with_name('%s.%d.tmp' % (cache.name, os.getpid()))
            part.write_text(json.dumps({'key': key, 'digests': {rel: sorted(v) for rel, v in found.items()}}),
                            encoding='utf-8')
            os.replace(part, cache)
        except OSError:
            pass
    return found


def sync_owner_check(project, owner=None, writing=False):
    """R03：驗 A1 與 A5 可核對的前提；不是 owner 身分驗證或原子鎖。"""
    branch = git_output(project, 'symbolic-ref', '--short', 'HEAD')
    upstream = git_output(project, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}')
    if upstream != 'origin/' + branch:
        raise ValueError('upstream 必須是 origin/' + branch)
    git_output(project, 'fetch', 'origin')  # 失敗即停止，不能信舊 tracking ref。
    head = git_output(project, 'rev-parse', 'HEAD')
    remote = git_output(project, 'rev-parse', upstream)
    if head != remote:
        raise ValueError('HEAD 與 upstream 未對齊，先完成 A1；不得接受 ahead／behind／分岔')
    def fields(text):
        return [line.split('：', 1)[-1].strip() for line in text.splitlines()
                if line.startswith('- **工作中**：')]
    local = fields(read(project / 'HANDOFF.md') or '')
    distant = fields(git_output(project, 'show', remote + ':HANDOFF.md'))
    if local != distant or len(local) != 1:
        raise ValueError('占用欄位缺失、重複或本機與遠端不一致')
    if owner is None:
        if writing or local != ['無（已交棒）']:
            raise ValueError('占用：寫入須先 A5 並以 --owner 明確提供本 session 的完整標記；空閒僅可預演')
    else:
        parts = owner.split('／')
        if (len(parts) < 2 or not all(p.strip().strip('`').strip() for p in parts[:2])
                or owner == '無（已交棒）' or local != [owner]):
            raise ValueError('占用：--owner 必須精確等於已推送的本 session 工作中標記')
    return head


def preflight(project, gen, plan, allow_dirty=False, accept_drift=(), owner=None, writing=False):
    why = target_reason(project)
    if why:
        plan.fail('目標', why)
        return
    dirty = git_output(project, 'status', '--porcelain')
    if dirty and not allow_dirty:
        plan.fail('dirty', '有未提交變更；先檢視，單一目標可用 --allow-dirty 明確接受，不自動 stash／commit')
    elif dirty:
        plan.msgs.append('  REVIEW dirty：已明確接受，仍檢查占用與客製漂移')
    try:
        plan.claim_head = sync_owner_check(project, owner, writing)
    except ValueError as e:
        plan.fail('同步資格', str(e))
    shared = WHOLE + (SURGICAL,)
    if plan.errors or not any(rel in shared and read(project / rel) is not None for _, _, rel in plan.writes):
        return
    known = published_hashes(gen)
    for _, _, rel in plan.writes:
        if rel not in shared:
            continue
        text = read(project / rel)
        if text is not None and shared_digest(rel, text) not in known[rel]:
            if rel not in accept_drift:
                plan.fail(rel, '客製漂移或來源不明，先人工比對；單一目標可用 --accept-drift ' + rel)
            else:
                plan.msgs.append('  REVIEW drift：明確接受覆蓋 ' + rel)


def deploy_gate():
    """→ 這份部署內容還不能寫進專案的原因；空清單才可以。讀不到紀錄也算不可以。"""
    try:
        return deploy_records.missing(ROOT)
    except (deploy_records.Stop, OSError) as e:
        return [str(e)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?', help='要同步的專案路徑')
    ap.add_argument('--all', action='store_true', help='掃 ROOTS 底下所有裝過骨架的專案')
    ap.add_argument('--root', action='append', type=pathlib.Path, help='搭配 --all，掃此目錄下一層；可重複')
    ap.add_argument('--exclude', action='append', default=[], help='搭配 --all 排除目錄名或完整路徑')
    ap.add_argument('--inventory', type=pathlib.Path, help='明列 path／status 的 JSON 清單，archived 不寫入')
    ap.add_argument('--allow-dirty', action='store_true', help='單一目標：接受已檢視的未提交變更，不略過占用與漂移')
    ap.add_argument('--accept-drift', action='append', choices=WHOLE + (SURGICAL,), default=[], help='單一目標：接受覆蓋已人工比對的共用檔／程式區')
    ap.add_argument('--write', action='store_true', help='實際寫入（預設只預演）')
    ap.add_argument('--owner', help='單一目標：A5 已推送的工作中欄位完整值，聲明本 session 為該 writer')
    ap.add_argument('--codex-only', action='store_true',
                    help='只更新 Codex 接線與其 Windows 啟動器，不更新 SKILL.md 或其他檔案')
    args = ap.parse_args()
    if sum(bool(x) for x in (args.project, args.all, args.inventory)) != 1:
        ap.error('project、--all、--inventory 必須擇一')
    if (args.root or args.exclude) and not args.all:
        ap.error('--root／--exclude 必須搭配 --all')
    if (args.allow_dirty or args.accept_drift) and not args.project:
        ap.error('接受 dirty／漂移只能明列單一專案，不可批次略過')
    if args.owner and not args.project:
        ap.error('--owner 只能明列單一專案；先逐專案接棒')
    if args.write and (not args.project or not args.owner):
        ap.error('--write 須單一專案搭配 --owner；先 A1–A5，批次僅可預演')

    if not (ROOT / 'src/kit/kit.md').exists():
        print('找不到 src/kit/kit.md——請在本 repo 根目錄執行')
        return 2
    try:
        decisions = (inventory_decisions(args.inventory.resolve()) if args.inventory else
                     discover_decisions(args.root, args.exclude) if args.all else
                     [(pathlib.Path(args.project).resolve(), None)])
    except (ValueError, OSError) as e:
        print('目標清單錯誤：' + str(e))
        return 2
    blocked = deploy_gate()
    if blocked:
        print('%s這份部署內容還不能發出去：%s。看現況：python3 -X utf8 tools/deploy_records.py'
              % ('🔴 沒有寫入任何東西，' if args.write else '🟡 只能預演，', '；'.join(blocked)))
        if args.write:
            return 2
    print('範圍：只含以下專案；全域 skill 副本須另行同步，不在 --all 內。')
    # 明列 active 的目標失效是失敗，不是掃描時的正常排除（R05）。
    failures = ['%s：%s' % (p, reason) for p, reason in decisions
                if reason and reason.startswith('inventory active 無法處理：')]
    for p, reason in decisions:
        label = ('FAIL' if reason and reason.startswith('inventory active 無法處理：') else
                 'EXCLUDE' if reason else 'INCLUDE')
        print('%s %s：%s' % (label, p, reason or '明確目標／Git 主 checkout'))
    targets = [p for p, reason in decisions if reason is None]
    if not targets:
        if failures:
            print('🔴 %d 個 active 目標無法處理，沒有可同步目標。' % len(failures))
        else:
            print('沒有目標。給一個專案路徑，或用 --all')
        return 2

    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='sync-project-'))
    planned = applied = absent = 0
    try:
        extract(tmp)
        print('權威版 v%s（%d 個目標）\n' % (version, len(targets)))
        for project in targets:
            # 本 repo 自己不是同步目標（2026-11-01）。`--all` 掃不到它（discover() 靠
            # handoff skill 發現專案，這裡刻意沒有），但手打一個路徑進來本來會過——而這個
            # repo 的 `.claude/settings.json` 與 `.codex/hooks.json` 跟 WIRING 同名，指的
            # 卻是它自己那支 `repo-git-check.sh`；覆蓋下去就變成指向這裡不存在的
            # `git-freshness.sh`，開場檢查從此靜默失效（實測預演真的會印出兩個 UPDATE）。
            # 擋在這裡，而不是在文件裡寫一句「不要這樣做」——那種規則只在有人記得時有效。
            if project == ROOT:
                print('%s\n  這是權威版 repo 自己，不是同步目標：它的兩份接線指向自己那支'
                      ' repo-git-check.sh，覆蓋下去會指到這裡不存在的 git-freshness.sh\n'
                      % project)
                failures.append('%s：是權威版 repo 自己，拒絕同步' % project)
                continue
            if not project.exists():
                print('%s\n  找不到這個資料夾\n' % project)
                failures.append('%s：找不到這個資料夾' % project)
                continue
            plan = sync(project, tmp, codex_only=args.codex_only)
            try:
                preflight(project, tmp, plan, args.allow_dirty, args.accept_drift, args.owner, args.write)
            except (ValueError, OSError) as e:
                plan.fail('preflight', str(e))
            print('%s' % project)
            print('\n'.join(plan.msgs))
            # 算不出來就整個目標跳過，一個檔都不寫（F03）：半套同步比沒同步更難查，
            # 因為看起來像是「同步過了」。
            if plan.errors:
                print('  → 這個目標有 %d 項算不出來，整個跳過，一個檔都沒改' % len(plan.errors))
                failures.append('%s：%s' % (project, '；'.join(plan.errors)))
                print()
                continue
            planned += plan.changed
            absent += len(plan.skips)
            if args.write and plan.changed:
                # 漂移檢查可能耗時；套用前再次 fetch／核對，不把 preflight 的舊值當新證據。
                try:
                    if sync_owner_check(project, args.owner, True) != plan.claim_head:
                        raise ValueError('觀測後 HEAD／遠端已前進，停止套用')
                except ValueError as e:
                    failures.append('%s：套用前同步資格失效：%s' % (project, e))
                    continue
                done, failed = apply_plan(plan)
                applied += len(done)
                if failed:
                    print('  🔴 寫入失敗：%s（%s）' % failed)
                    print('  已經套用：%s' % ('、'.join(done) or '無'))
                    print('  還沒套用：%s' % '、'.join(plan.pending(done)))
                    failures.append('%s：寫到 %s 失敗（%s），已套用 %d 項'
                                    % (project, failed[0], failed[1], len(done)))
                else:
                    report_update(project)
            print()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        print('🔴 %d 個目標沒有完成：' % len(failures))
        for f in failures:
            print('   ' + f)
    if absent:
        print('🟡 有 %d 個檔專案裡沒有，沒更新也沒比對（上面的 skip）；本工具不補裝，'
              '到專案跑 tools/check_system.py 看是不是必備。' % absent)
    if not planned and not failures:
        print('%s都已經是 v%s，沒有東西要改。' % ('專案裡有的檔' if absent else '全部', version))
        return 0
    if planned:
        if args.write:
            print('共套用 %d／%d 項。**還沒 commit**——到各專案照 skill 的 B 模式收尾：'
                  '核對制度檢查結果、明確 stage 這幾個檔、看過 staged 清單再 commit。'
                  % (applied, planned))
        else:
            print('預演：共 %d 項要改。加 --write 才寫入。' % planned)
    # 任何目標沒完成就非零退出：呼叫方（人或 CI）唯一看得到的訊號就是結束碼。
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
