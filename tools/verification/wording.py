"""共用規則與 handoff skill 的文字：必備句、預算、拆分與規則對照。"""
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import types

from verification import documents
from verification.common import (
    find_bash, kit_text, product_checker, pushd, read_lf, record, ROOT, run, SHARED_END, SHARED_START,
    SKILL_DIR, SKILL_FILES, skill_text, tool_env, write_lf,
)
from verification.hooks import FACTS_MAX_LINES, facts_output_problems
SKILL_ROUTINE = ('SKILL.md', 'mode-a.md')       # 正常接棒要讀的兩個檔
SKILL_FILE_LIMIT = 12000   # 入口與 mode-a.md 以外，每個檔的上限（範本說明第 2 節 handoff skill 的膨脹控制，2026-12-09 Q67）
SKILL_ROUTINE_LIMIT = 6000                       # skill 拆分設計稿第 3 節（2026-11-10）。v3 起 skill 是碰到才讀的參考檔（D12），這個上限只守它的大小
KIT_DOC = ROOT / 'src/kit/kit.md'
# 常態入口預算的數字只寫在範本說明第 2 節（F22）；本檔照句型讀出來，句子改寫時讀不到就 FAIL，
# 不退回寫死的數字。
BUDGET_SENTENCES = (
    (('shared_lines', 'agents_lines', 'handoff_lines'),
     r'共用制度最多 (\d+) 行，專案的 `AGENTS\.md` 全檔最多 (\d+) 行，`HANDOFF\.md` 最多 (\d+) 行'),
    (('shared_kib', 'agents_kib', 'handoff_kib'),
     r'共用制度最多 (\d+) KiB，專案的 `AGENTS\.md` 全檔最多 (\d+) KiB，`HANDOFF\.md` 最多 (\d+) KiB'),
    (('claude_lines', 'facts_lines'), r'`CLAUDE\.md` (\d+) 行；開場 hook 輸出 ≤ (\d+) 行'),
)
# 部署後 check_system.py 的常數 ← 預算的哪個數字（KiB 換成位元組）
BUDGET_CONSTANTS = (
    ('SHARED_MAX_LINES', 'shared_lines', 1), ('SHARED_MAX_BYTES', 'shared_kib', 1024),
    ('AGENTS_MAX_LINES', 'agents_lines', 1), ('AGENTS_MAX_BYTES', 'agents_kib', 1024),
    ('HANDOFF_MAX_LINES', 'handoff_lines', 1), ('HANDOFF_MAX_BYTES', 'handoff_kib', 1024),
    ('CLAUDE_MAX_LINES', 'claude_lines', 1),
)


def entry_budget(kit_text):
    """從範本說明的「### 常態入口預算」一節讀出數字；讀不到就丟 ValueError。"""
    section = re.search(r'^### 常態入口預算\n(.*?)(?=^#{1,3} |\Z)', kit_text, re.M | re.S)
    if not section:
        raise ValueError('範本說明找不到「### 常態入口預算」一節')
    budget = {}
    for keys, pattern in BUDGET_SENTENCES:
        hits = re.findall(pattern, section[1])
        if len(hits) != 1:
            raise ValueError('「常態入口預算」要有且只有一句「%s」（讀到 %d 句）'
                             % (pattern.replace('\\', '').replace('(d+)', 'N'), len(hits)))
        budget.update(zip(keys, map(int, hits[0])))
    return budget


def budget_constant_problems(budget, checker, facts_max=None):
    """部署後 check_system.py 的預算常數、本檔的開場 hook 行數，要等於範本說明的數字。"""
    bad = []
    for name, key, unit in BUDGET_CONSTANTS:
        want = budget[key] * unit
        got = getattr(checker, name, None)
        if got != want:
            bad.append('check_system.py 的 %s 是 %r，範本說明是 %d' % (name, got, want))
    facts_max = FACTS_MAX_LINES if facts_max is None else facts_max
    if facts_max != budget['facts_lines']:
        bad.append('開場 hook 輸出上限 %d 行，範本說明是 %d 行' % (facts_max, budget['facts_lines']))
    return bad


def shared_rules(agents):
    """AGENTS.md 裡開始與結束標記之間的共用制度（含兩行標記）；找不到就回空字串。"""
    if agents.count(SHARED_START) != 1 or agents.count(SHARED_END) != 1:
        return ''
    a = agents.index(SHARED_START)
    b = agents.index(SHARED_END) + len(SHARED_END)
    return agents[a:b] if a < b else ''


AGENTS_STOP_TOKENS = ('歷史分岔、fetch 失敗、來源不明的未提交變更', '停下來告訴使用者', '本機要跟 origin 一致')


def agents_stop_problems(agents):
    shared = shared_rules(agents)
    return ['AGENTS.md 共用制度缺：' + t for t in AGENTS_STOP_TOKENS if t not in shared]


# A5／B9 回報模板裡那行 `session：`。改 session 名稱是整套程序裡唯一不留 repo 痕跡的動作，
# 所以它沒有辦法被真正地「驗」——能釘的只有「回報模板有沒有逼人講」。這一項守的就是那一行
# 別被後人順手刪掉：刪掉之後規則還在文件裡，但漏掉就再也看不出來，跟沒有這條規則一樣。
RENAME_LINE = 'session：'


def rename_block(text, heading):
    """取某個步驟標題底下第一個 ```text 區塊的內容；找不到回 None。"""
    i = text.find(heading)
    if i < 0:
        return None
    j = text.find('```text', i)
    if j < 0:
        return None
    k = text.find('```', j + len('```text'))
    if k < 0:
        return None
    return text[j + len('```text'):k]


def rename_line_problems(skill):
    """回傳問題清單；空清單＝兩個模板都把改名寫進去了。"""
    problems = []
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading)
        if block is None:
            problems.append('%s 底下找不到 ```text 回報模板' % heading.strip())
            continue
        hit = [l.strip() for l in block.splitlines() if l.strip().startswith(RENAME_LINE)]
        if not hit:
            problems.append('%s 的回報模板沒有「%s」那一行' % (heading.strip(), RENAME_LINE))
        elif '不適用' not in hit[0]:
            # 少了這個選項，沒有改名能力的工具（例如 Codex CLI）就只剩「整行省掉」
            # 一條路可走，必填會退化成「有能力的工具才填」——正好放掉要守的那一半。
            problems.append('%s 的「%s」那一行沒有留「不適用」這個選項'
                            % (heading.strip(), RENAME_LINE))
    return problems


def step_rename_line(dest):
    """A5／B9 回報模板要有必填的 `session：` 一行，而且留著「不適用」選項。

    改 session 名稱不留 repo 痕跡，漏做完全無聲（2026-11-01 量到六個收尾 session 有兩個漏了）。
    為什麼漏沒有量過，所以做法是讓「有沒有做」露出來，不是猜原因。
    """
    skill = skill_text(dest)
    problems = rename_line_problems(skill)
    if problems:
        record('FAIL', '改名寫進回報模板', '；'.join(problems))
        return False

    # 負向測試：一個永遠回 ok 的檢查跟沒有這一項在畫面上一模一樣。
    a5 = 'session：㊣　<MM.DD.HH｜主題>｜工作中｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次'
    b9 = 'session：↗　<MM.DD.HH｜主題>｜已交棒｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次'
    cases = (
        ('A5 那一行被刪掉', skill.replace(a5 + '\n', '')),
        ('B9 那一行被刪掉', skill.replace(b9 + '\n', '')),
        ('「不適用」選項被拿掉', skill.replace('（已改）／不適用：<本工具不能改名>', '（已改）')),
    )
    bad = []
    for name, mutated in cases:
        if mutated == skill:
            # 改壞的字串沒對上就等於沒測到，而它會安靜地「通過」。
            bad.append('%s：負向測試沒改到任何字，字串對不上了' % name)
        elif not rename_line_problems(mutated):
            bad.append('%s：沒被擋下' % name)
    if bad:
        record('FAIL', '改名寫進回報模板', '；'.join(bad))
        return False
    record('OK', '改名寫進回報模板',
           'A5／B9 模板各有一行 session：且留著「不適用」；三個負向測試都擋得住')
    return True


SESSION_RESUME_RULE = '是 `↗` 時收到任何新訊息，先改回 `㊣`'


def session_resume_problems(skill, agents):
    """續聊的程序契約；不模擬模型或外部 session 改名工具。

    「每則新訊息先恢復工作中」由每個 session 都載入的 AGENTS.md 共用制度承載（v3 第 5 節），
    skill 這邊守命名與交棒計數的程序句子。
    """
    problems = []
    if SESSION_RESUME_RULE not in shared_rules(agents):
        problems.append('AGENTS.md 共用制度缺續聊恢復規則')
    # 命名規則分散在入口（摘要）、mode-b.md（計數）與 reasons.md（細則），所以看整個 skill 目錄；
    # 入口自己該有哪些句子由「skill 拆分」守。
    naming = skill
    required = (
        '每則使用者新訊息都先檢查 session 狀態',
        '包含只問問題、補充、更正與致謝',
        '先用改名工具恢復 `㊣ 工作中`，再回答或執行任務',
        '保留原本的 `MM.DD.HH`、主題與交棒次數',
        '只讀續聊不改 HANDOFF、不 commit、不 push，也不為了結束回答再交棒',
        '續聊要改檔前重新走 A1–A5，重查 origin 的工作中標記',
        '續聊回覆必須有 `session：` 一行',
        '交棒次數的家是該 session 標題尾端的 `｜交棒<N>次`，新 session 從 0 起算',
        '只有 B1–B8 完成且 B8 push 成功，才在 B9 把 N 加 1',
        '開工標記、中途安全點、失敗的 push 與重複回報同一次成功交棒都不增加',
        '交棒≥1次',
        '沒有改名能力的工具，以同一 session 最近一次 `session：` 回報保存 N',
        '舊 session 要明確重新讀取新版 skill',
    )
    problems.extend('命名程序缺規則：' + rule for rule in required if rule not in naming)
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading) or ''
        session_line = next((l for l in block.splitlines() if l.strip().startswith(RENAME_LINE)), '')
        # 可改名與不適用兩邊都要留計數，避免沒有工具時默默丟失 N。
        if session_line.count('交棒<N>次') != 2:
            problems.append(heading.strip() + ' 回報缺累計交棒次數')
    b9 = skill.partition('### B9 ')[2].partition('## C.')[0]
    if '依「同一 session 的交棒計數」將 N 加 1' not in b9:
        problems.append('B9 沒套用交棒計數')
    return problems


def step_session_resume(dest):
    skill = skill_text(dest)
    pointer = read_lf(dest / 'AGENTS.md')
    problems = session_resume_problems(skill, pointer)
    # 每個守門條件都故意拿掉一次；沒有改到字串也必須失敗，不能空測。
    rules = (
        '每則使用者新訊息都先檢查 session 狀態',
        '包含只問問題、補充、更正與致謝',
        '先用改名工具恢復 `㊣ 工作中`，再回答或執行任務',
        '保留原本的 `MM.DD.HH`、主題與交棒次數',
        '只讀續聊不改 HANDOFF、不 commit、不 push，也不為了結束回答再交棒',
        '續聊要改檔前重新走 A1–A5，重查 origin 的工作中標記',
        '續聊回覆必須有 `session：` 一行',
        '交棒次數的家是該 session 標題尾端的 `｜交棒<N>次`，新 session 從 0 起算',
        '只有 B1–B8 完成且 B8 push 成功，才在 B9 把 N 加 1',
        '開工標記、中途安全點、失敗的 push 與重複回報同一次成功交棒都不增加',
        '交棒≥1次',
        '沒有改名能力的工具，以同一 session 最近一次 `session：` 回報保存 N',
        '舊 session 要明確重新讀取新版 skill',
        '依「同一 session 的交棒計數」將 N 加 1',
    )
    cases = [(rule, skill.replace(rule, ''), pointer) for rule in rules]
    cases.append(('AGENTS.md 續聊恢復規則', skill, pointer.replace(SESSION_RESUME_RULE, '')))
    for heading in ('### A5 ', '### B9 '):
        block = rename_block(skill, heading) or ''
        cases.append((heading + '計數', skill.replace(block, block.replace('交棒<N>次', '')), pointer))
    for name, changed_skill, changed_pointer in cases:
        if (changed_skill, changed_pointer) == (skill, pointer):
            problems.append('負向測試沒改到字串：' + name)
        elif not session_resume_problems(changed_skill, changed_pointer):
            problems.append('負向測試未擋住：' + name)
    if problems:
        record('FAIL', '續聊狀態與計數', '；'.join(problems))
        return False
    record('OK', '續聊狀態與計數',
           'AGENTS.md 共用制度與 skill 參考檔涵蓋逐訊息恢復、只讀續聊、重查占用、累計與舊版恢復；'
           '%d 個負向測試通過（未呼叫模型／改名工具）' % len(cases))
    return True


FRESHNESS_DAYS = 90
# 權威清單在部署包「這張表的保鮮期」那一段，這裡只是它的副本（用途只有放進 fail 訊息）。
# 網址要跟部署包同步改，指著轉址等於每次重查都先撞一次牆。
FRESHNESS_PAGES = ('code.claude.com/docs/en/hooks', 'code.claude.com/docs/en/memory',
                   'learn.chatgpt.com/docs/hooks', 'learn.chatgpt.com/docs/build-skills')


def step_table_freshness():
    """「跨工具與跨平台」那張表的查證日期不得超過 FRESHNESS_DAYS 天。

    外部工具能力的斷言會無聲過期，同一種錯踩過兩次，第一次之後加的警告沒擋住第二次。
    這一項只保證有人看過日期，不保證真的重查；90 天一次，不會變成反射動作。
    """
    if os.environ.get('BOOTSTRAP_FRESHNESS') == 'off':
        record('SKIP', '跨工具表保鮮期', 'BOOTSTRAP_FRESHNESS=off')
        return True
    today = datetime.date.today()
    problem, checked, age = freshness_problem(kit_text(), today)
    # 反例：日期太舊、找不到日期，都要被報出來（F29：日期還新時這項本來沒有東西可抓）。
    if not freshness_problem('查證日期：2000-01-01', today)[0] or not freshness_problem('沒有日期', today)[0]:
        problem = problem or '反例沒被抓到：過期或缺查證日期被當成還新'
    if problem:
        record('FAIL', '跨工具表保鮮期', problem)
        return False
    record('OK', '跨工具表保鮮期', '查證日期 %s，%d 天內（上限 %d）；2 個反例' % (checked, age, FRESHNESS_DAYS))
    return True


def freshness_problem(kit, today):
    """回傳 (問題或空字串, 查證日期, 天數)。"""
    m = re.search(r'查證日期：(\d{4})-(\d{2})-(\d{2})', kit)
    if not m:
        return '「跨工具與跨平台」那節找不到「查證日期：YYYY-MM-DD」——這一項是靠它判斷的', None, None
    checked = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    age = (today - checked).days
    if age > FRESHNESS_DAYS:
        return ('查證日期 %s 已經 %d 天（上限 %d）。先真的重讀這幾頁再改日期：%s。'
                '只是要跑別的驗證就 BOOTSTRAP_FRESHNESS=off'
                % (checked, age, FRESHNESS_DAYS, '、'.join(FRESHNESS_PAGES))), checked, age
    return '', checked, age


# 只守已知回歸，不把所有「未解」「沒觸發」都擋掉，也不掃表頭的歷史變更記錄。
# 若未來有新證據改變結論，應連同本表一起更新；不是用保鮮期代替實際查證。
STALE_TOOL_PROSE = (
    ('2.0 仍列未測', r'2\.0\s*(?:未測|尚未測)'),
    ('CLI／2.0 仍列未測', r'(?:還沒|尚未)在\s*2\.0\s*與\s*CLI\s*上測過'),
    ('Antigravity 仍列未附接線', r'Antigravity\s*骨架(?:還沒|尚未)附接線'),
    ('skill 仍被稱作唯一入口', r'那是這個工具上唯一的入口'),
    ('IDE 追查又列下一步', r'要查就在\s*IDE\s*上重跑'),
)


def stale_tool_prose_problems(text):
    # 表頭的 dated changelog 保留事故史；第一個二級標題之後才是現行說明與範本。
    body = re.search(r'^## ', text, re.M)
    current = text[body.start():] if body else text
    current = re.sub(r'\s+', ' ', current.replace('`', '').replace('**', ''))
    return [label for label, pattern in STALE_TOOL_PROSE if re.search(pattern, current)]


def step_tool_prose(dest):
    documents = (
        ('部署包正文', kit_text()),
        ('本 repo ARCHITECTURE', (ROOT / 'ARCHITECTURE.md').read_text(encoding='utf-8')),
        ('重生 ARCHITECTURE', (dest / 'ARCHITECTURE.md').read_text(encoding='utf-8')),
        ('重生 handoff skill', skill_text(dest)),
    )
    problems = [f'{name}：{problem}' for name, text in documents
                for problem in stale_tool_prose_problems(text)]
    regressions = (
        'IDE `1.107.0` 沒觸發、2.0 未測。',
        '而那正是還沒在 2.0 與 CLI 上測過的事。',
        'Antigravity 骨架還沒附接線。',
        '**那是這個工具上唯一的入口**。',
        '要查就在 IDE 上重跑這份接線。',
    )
    for name, text in documents:
        for old in regressions:
            if not stale_tool_prose_problems(text + '\n' + old):
                problems.append(f'負向測試未擋住（{name}）：{old}')
    control = ('> 2026-10-30 當時寫的是：2.0 未測、Antigravity 骨架還沒附接線。\n'
               '\n## 現況\nCLI／2.0 已實測；IDE 沒觸發，原因未解、不再追查。\n')
    if stale_tool_prose_problems(control):
        problems.append('範圍測試誤擋歷史紀錄或 IDE 未解事實')
    if problems:
        record('FAIL', '跨工具過期敘述', '；'.join(problems))
        return False
    record('OK', '跨工具過期敘述',
           '正文與重生範本無已知舊斷言；%d 個回歸負向測試通過，歷史紀錄與 IDE 未解事實保留'
           % (len(documents) * len(regressions)))
    return True


def flow_contract_problems(skill):
    """F11：檢查結構與關鍵操作契約，不宣稱測到模型遵循。"""
    bad = []
    table = re.search(r'### A／B／C 狀態轉移.*?(?=\n\*\*證據的範圍)', skill, re.S)
    expected = {
        '待接棒': ('A1', 'fetch exit 0', 'ahead=0、behind=0', '停下'),
        '已定位': ('A4', '結束碼', 'A5 開工成功後'),
        '開工中': ('HANDOFF', 'push exit 0', 'origin', '停止修改'),
        '工作中': ('B7 → B8', 'exit 0', 'upstream', '工作中'),
        '待交棒': ('B7', 'exit 0', '無（已交棒）', '不可發布'),
        '已交棒': ('B9', 'origin', '重走 A'),
    }
    rows = {}
    if table:
        for line in table.group().splitlines():
            if line.startswith('|'):
                cells = [c.strip() for c in line.strip('|').split('|')]
                if cells[0] in expected:
                    if cells[0] in rows:
                        bad.append('重複狀態：' + cells[0])
                    rows[cells[0]] = cells
    for state, tokens in expected.items():
        cells = rows.get(state, [])
        if len(cells) != 5 or not all(cells) or any(t not in ' '.join(cells) for t in tokens):
            bad.append('狀態缺前提／操作／證據／失敗處理：' + state)

    contracts = (
        ('### A1 ', 'ahead-only（ahead > 0、behind = 0） | **停**'),
        ('### A1 ', 'fetch 失敗（非零退出） | **停**'),
        ('### A1 ', 'HEAD...@{upstream}'),
        ('### A2 ', '切換到工作分支後重跑 A1'),
        ('### A4 ', '此步只記錄差異與結束碼、不修改專案檔案'),
        ('### A4 ', '開工標記 push 成功後'),
        ('### A5 ', '這是開工 push 例外'),
        ('### A5 ', 'push 成功後重讀 origin'),
        ('### B1 ', '動任何檔案、提交或推送前先核對占用'),
        ('### B1 ', '已確認推送的完整標記比對'),
        ('### B1 ', '無法確認歸屬就停下'),
        ('### B1 ', '使用者明確確認舊標記與工作屬於自己時，照 `mode-a-stop.md` A2.5 選項 2 接手'),
        ('### B7 ', 'B6 覆寫完成後'),
        ('### B7 ', 'tools/check_system.py'),
        ('### B7 ', 'exit 0 才提交發布'),
        ('### B7 ', 'B3 後改過，連 B3 也重跑'),
        ('### B8 ', '比對 B1 的占用分支 SHA 與完整標記'),
        ('### B8 ', '兩者任一對不上就停下，不推送'),
        ('### B8 ', 'fetch 失敗 → **停下**'),
        ('## C.', '保留本 session 的「工作中」標記'),
        ('## C.', '不走 B6 的釋出標記與 B9 的交棒計數'),
    )
    for heading, token in contracts:
        part = skill.split(heading, 1)[-1].split('\n### ', 1)[0].split('\n## ', 1)[0]
        if heading not in skill or token not in part:
            bad.append(heading + '缺契約：' + token)
    mode = skill.split('## 判斷模式', 1)[-1].split('### A／B／C', 1)[0]
    # 交棒只由使用者決定（Q31），不能退回「準備 push 預設先做 B」。
    for token in ('使用者沒要求就不得自行交棒', 'A5 開工標記與 C 中途安全點都不宣稱交棒'):
        if token not in mode:
            bad.append('入口缺：' + token)
    b7 = skill.split('### B7 ', 1)[-1].split('### B8 ', 1)[0]
    stage_pos = b7.find('git diff --cached --name-only')
    verify_pos = b7.find('tools/check_system.py --staged')
    if stage_pos < 0 or verify_pos < stage_pos:
        bad.append('R07 必須先檢視 stage 集合再執行 --staged 驗證')
    return bad


def step_flow_contract(dest, tmp):
    skill = skill_text(dest)
    bad = flow_contract_problems(skill)
    # 每種契約都故意拿掉一次，避免檢查器永遠回成功。
    mutations = ('| 待接棒 |', '| 已定位 |', '| 開工中 |', '| 工作中 |', '| 待交棒 |', '| 已交棒 |',
                 'ahead-only（ahead > 0、behind = 0）', 'fetch 失敗（非零退出）',
                 '切換到工作分支後重跑 A1', '此步只記錄差異與結束碼、不修改專案檔案',
                 '這是開工 push 例外', 'push 成功後重讀 origin', 'B6 覆寫完成後',
                 'B3 後改過，連 B3 也重跑', 'fetch 失敗 → **停下**',
                 '保留本 session 的「工作中」標記', '不走 B6 的釋出標記與 B9 的交棒計數',
                 '使用者沒要求就不得自行交棒', 'A5 開工標記與 C 中途安全點都不宣稱交棒')
    mutations += ('tools/check_system.py --staged', 'git diff --cached --name-only',
                  '動任何檔案、提交或推送前先核對占用', '已確認推送的完整標記比對', '無法確認歸屬就停下',
                  '使用者明確確認舊標記與工作屬於自己時，照 `mode-a-stop.md` A2.5 選項 2 接手',
                  '比對 B1 的占用分支 SHA 與完整標記', '兩者任一對不上就停下，不推送')
    for token in mutations:
        mutated = skill.replace(token, '移除契約')
        if mutated == skill or not flow_contract_problems(mutated):
            bad.append('負向測試未擋：' + token)
    record('FAIL' if bad else 'OK', '協作狀態契約', '；'.join(bad) if bad else
           '六狀態與 A1／A2／A4／A5／B1／B7／B8／C 契約齊備；27 個負向測試通過，含 R07 stage 順序（不代表模型遵循）')

    bash = find_bash()
    if not bash:
        record('SKIP', 'Git 異常提示', '缺少可用 bash')
        return
    origin, work, peer = (tmp / n for n in ('flow-origin.git', 'flow-work', 'flow-peer'))
    def must(args, cwd=None):
        r = run(['git', *args], cwd=cwd)
        if r.returncode:
            raise RuntimeError('Git fixture 失敗：' + r.stderr)
        return r
    must(['init', '-q', '--bare', str(origin)])
    must(['init', '-q', '-b', 'main', str(work)])
    write_lf(work / 'file', 'init\n')
    must(['add', 'file'], work)
    must(['commit', '-qm', 'init'], work)
    must(['remote', 'add', 'origin', str(origin)], work)
    must(['push', '-qu', 'origin', 'main'], work)
    must(['clone', '-q', '-b', 'main', str(origin), str(peer)])
    write_lf(work / 'file', 'local\n')
    must(['commit', '-qam', 'local'], work)
    # 本 repo 的 repo-git-check.sh 是 3.10 的逐字副本（「本 repo 開場 hook」逐位元組比對），不重跑。
    scripts = [('部署 hook', read_lf(dest / '.claude/hooks/git-freshness.sh'))]
    issues = []
    # 2026-11-13（v3 D12）：部署出去的 hook 只報事實，「停下來」寫在 AGENTS.md 的共用規則 3；
    # 不准建議 rebase。
    facts_marks = {'ahead-only': '落後 origin/main 0 個 commit、領先 1 個',
                   'diverged': '落後 origin/main 1 個 commit、領先 1 個',
                   'fetch failure': 'fetch origin 失敗'}

    def deployed_ok(state, out):
        return facts_marks[state] in out and 'git pull --rebase' not in out and not facts_output_problems(out)

    def check_scripts(state):
        for name, source in scripts:
            path = tmp / 'flow-probe.sh'
            write_lf(path, source)
            r = run([bash, str(path)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
            if r.returncode or not deployed_ok(state, r.stdout):
                issues.append(name + ' ' + state + ' 沒有照實報出狀態，或給了 rebase 建議')
    check_scripts('ahead-only')
    write_lf(peer / 'file', 'remote\n')
    must(['commit', '-qam', 'remote'], peer)
    must(['push', '-q', 'origin', 'main'], peer)
    check_scripts('diverged')
    # 在真分岔 fixture 上植入舊建議，儀器必須辨識這是錯誤提示。
    old = scripts[0][1].replace('exit 0\n', 'echo "[facts] 開工前必須先整合（git pull --rebase）"\nexit 0\n')
    path = tmp / 'flow-old.sh'
    write_lf(path, old)
    r = run([bash, str(path)], cwd=work, env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
    if old == scripts[0][1] or deployed_ok('diverged', r.stdout):
        issues.append('負向測試未重現舊分岔建議')
    must(['remote', 'set-url', 'origin', str(tmp / 'missing-origin.git')], work)
    check_scripts('fetch failure')
    # 停下來的條件改住在 AGENTS.md 共用制度。
    agents = read_lf(dest / 'AGENTS.md')
    issues.extend(agents_stop_problems(agents))
    if not agents_stop_problems(agents.replace(AGENTS_STOP_TOKENS[0], '移除條件')):
        issues.append('負向測試未重現：拿掉停止條件應該被擋')
    record('FAIL' if issues else 'OK', 'Git 異常提示', '；'.join(issues) if issues else
           '部署 hook 實跑 ahead-only／分岔／fetch 失敗都照實報出、不建議 rebase，AGENTS.md 共用制度有停止條件；'
           '本 repo hook 是它的逐字副本；植入 rebase 建議與拿掉停止條件兩個負向測試')


def core_priority_problems(skill, protocol=None, readme=None):
    """2026-11-17（v3 Q41）起部署包不再產出交接協定，protocol 只在測舊實例時才給。"""
    bad = []
    for name, text in (('skill', skill), ('protocol', protocol)):
        if text is None:
            continue
        if text.count('**核心優先序：SKILL.md**') != 1:
            bad.append(name + ' 核心優先序不唯一或不一致')
        for token in ('不同步的專案實例', '升級時須人工遷移', '不得在單一專案就地修改共用 skill',
                      'override', '使用者明確指示仍優先'):
            if token not in text:
                bad.append(name + ' 缺 ' + token)
        if re.search(r'兩者衝突時.*(?:以協定為準|以本檔為準)', text):
            bad.append(name + ' 恢復舊優先序')
    if readme is not None:
        plain = readme.replace('**', '')
        if '核心優先序：SKILL.md' not in plain or '使用者明確指示仍優先' not in plain:
            bad.append('README 缺核心優先序或使用者優先宣告')
        if re.search(r'兩者衝突(?:時)?.*以協定為準', plain):
            bad.append('README 恢復舊優先序')
    return bad


def step_core_priority(dest, tmp):
    import sync_project as syncer
    skill = skill_text(dest)
    bad = core_priority_problems(skill)
    readme = read_lf(ROOT / 'README.md')
    bad.extend(core_priority_problems(skill, readme=readme))
    for mutant in (readme.replace('核心優先序：SKILL.md', '舊優先序'),
                   readme + '\n兩者衝突以協定為準。\n',
                   readme + '\n兩者衝突時**以協定為準**。\n'):
        if not core_priority_problems(skill, readme=mutant):
            bad.append('R06 README 負向測試沒擋住反向或缺失宣告')
    for token in ('**核心優先序：SKILL.md**', '升級時須人工遷移', '不得在單一專案就地修改共用 skill'):
        if not core_priority_problems(skill.replace(token, '舊規則')):
            bad.append('負向測試未擋 ' + token)
    # 不依賴 Git 歷史也可驗：把 skill 頂端的舊宣告還原。
    if not core_priority_problems('兩者衝突時**以協定為準**，並就地修正本檔。\n' + skill):
        bad.append('反向優先序未擋')
    project = tmp / 'priority-project'
    shutil.copytree(dest, project)
    (project / 'docs/ai-notes').mkdir(parents=True, exist_ok=True)
    write_lf(project / 'docs/ai-notes/handover-protocol.md', '舊協定，專案自訂規則保留\n')
    plan = syncer.sync(project, dest)
    if not any('MIGRATE' in m for m in plan.msgs) or not any('核心版本' in m for m in plan.msgs):
        bad.append('同步未列核心版本與人工遷移需求')
    if any(rel == 'docs/ai-notes/handover-protocol.md' for _, _, rel in plan.writes):
        bad.append('同步覆蓋專案協定')
    record('FAIL' if bad else 'OK', '核心與實例優先序', '；'.join(bad) if bad else
           'skill 與 README 宣告一致、override 範圍明確、7 個負向測試；'
           '同步對舊實例列核心版本與 MIGRATE，不改寫')


def coordination_problems(skill):
    """2026-11-17（v3 Q41）：交接協定移出部署包，只剩 skill 的 A2.5 與 A5 要帶著這些邊界。"""
    bad = []
    a25 = skill.split('### A2.5 ', 1)[-1].split('### A3 ', 1)[0]
    a5 = skill.split('### A5 ', 1)[-1].split('### A6 ', 1)[0]
    for label, text, tokens in (
        ('A2.5', a25, ('接力式 single-writer', '協調訊號，不是互斥鎖', '同一工作樹不得同時有兩個 writer',
                       '不得自動奪取 writer', '不是穩定 owner token', '同時記錄觀測到的', '原子 claim 尚未實作', '未做並行實驗')),
        ('A5', a5, ('協調訊號，不是互斥鎖', 'SHA 與 A2.5 觀測值不同就停止', '不能當一般 merge 衝突合併', '不等於取得原子 claim'))):
        for token in tokens:
            if token not in text:
                bad.append(label + ' 缺 ' + token)
    return bad


def step_coordination(dest):
    skill = skill_text(dest)
    bad = coordination_problems(skill)
    probes = ('協調訊號，不是互斥鎖', '不得自動奪取 writer', '原子 claim 尚未實作', '未做並行實驗')
    for token in probes:
        if not coordination_problems(skill.replace(token, '移除邊界')):
            bad.append('負向測試未擋 ' + token)
    record('FAIL' if bad else 'OK', '接力協調邊界', '；'.join(bad) if bad else
           'A2.5／A5 明列協調範圍、SHA 比對與禁止自動奪取；4 個負向測試，不代表並行互斥實測')


SPLIT_BASELINE = ROOT / 'tools/skill_split_baseline.json'
# skill 入口必須自己帶著的句子：停止條件與禁令。每個 session 都要守的句子在 AGENTS.md 共用制度
# （SHARED_MUST），這裡不重複（v3 第 5 節；取捨經過看 Git 歷史）。
ENTRY_MUST = (
    '不要憑空建立交接檔案', '`reset --hard`', '`push --force`', '自行 `stash`',
    '接棒時 ahead-only', 'fetch 失敗',
    '功能分支要併進 `main`', '憑證缺失', 'HANDOFF 沒授權的破壞性操作', '建 GitHub repo 與第一次 push',
    '~/.claude/skills/handoff/', '使用者沒要求就不得自行交棒',
)
# AGENTS.md 共用制度（開始與結束標記之間）必須有的條件（v3 第 5 節、Q57、Q58）：
# 每條共用規則至少一句在這裡，整條被刪會被擋；大段與三個 ### 節的標題也列進來，結構被改掉會被擋。
SHARED_MUST = (
    '## 共用制度', '### 協作目標', '### 環境事實', '### 共用規則',
    '本機的檔案可能是舊的', '唯一的訊號是 origin 上 `HANDOFF.md` 的「工作中」那一行',
    '`[facts]`', '開場 `[facts]` 有不正常的值，或使用者要求交棒時', '.claude/skills/handoff/',
    'session 命名：工具能改名才做',
    '要先推成你自己', '推不上去就不算', '只讀、只回答問題的 session 不寫',
    '「工作分支」寫了分支名，就在那條分支上做', '`main` 上的測試要一直是過的',
    '不改檔、不推送，停下來告訴使用者', 'origin 上的「工作中」是別人，或確認不了是不是你',
    '歷史分岔、fetch 失敗、來源不明的未提交變更',
    '不提交祕密或金鑰樣式的內容', '`.gitignore` 排除的東西', '不用 `git add -A` 或 `git add .`',
    '`reset --hard`', 'force push', '自行 stash',
    '沒驗證過的事不寫成已驗證',
    # 2026-12-08 期 1 B-4：v4 新增與改寫的共用規則（F20、F55、F44b、F42b、F48、F54、F51、F3、F10a）
    '接棒時跑 `HANDOFF.md` 的「驗證指令」', '證據不足的項目標「未驗證」',
    '停下來告訴使用者哪件事沒確認', '確認不了該接續哪個版本、這份工作歸誰',
    '等使用者決定的事不代為決定', '相依於它的工作先停',
    '授權要涵蓋操作、對象與影響範圍', '會產生額外費用、或超出使用者已授權用途或額度的操作，先取得同意',
    '用子代理時，它沿用這個任務的範圍、權限與用量限制',
    'AI 只提案；採用的條文跟 `docs/history.md` 的那一筆放在同一個 commit',
    '回報檢查結果只用三種：通過、未達成、未驗證', '成果在 repo 外時，「repo 外成果」寫明在哪、已確認的狀態與待辦',
    '使用者要求交棒時才交棒', '沒要求就保留你的「工作中」',
    '確認 origin 上的「工作中」標記確由本 session 推上', '「工作中」改回 `無（已交棒）`',
    '<符號>　MM.DD.HH｜<主題>｜<狀態>｜交棒<N>次', '兩種狀態：`㊣` 工作中、`↗` 已交棒',
    '交棒的 push 成功後才改 `↗`，N 加 1', '是 `↗` 時收到任何新訊息，先改回 `㊣`',
    '各寫一行 `session：<實際標題>`', '`session：不適用：<原因>；交棒<N>次`',
)
MODE_A_MUST = (
    '印出幾行 `[facts]`', 'bash .claude/hooks/git-freshness.sh', '不要自己判斷「大概沒事」', '`mode-a-stop.md`',
    '切換後重做 A1', '都不能寫成通過',
    'session：㊣　<MM.DD.HH｜主題>｜工作中｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次',
    '只讀、只問問題的 session 不寫開工標記', '**工具欄不能省**', '遠端 SHA 跟 A1 記下的不同就停',
    'push 失敗就不是「已標記」', '不是互斥鎖',
)


def shared_rules_problems(agents, version):
    """AGENTS.md 共用制度（v3 第 5 節）：標記成對、內容齊、版本與 VERSION 相同；預算由「常態入口預算」量。"""
    shared = shared_rules(agents)
    if not shared:
        return ['AGENTS.md 找不到成對的共用制度開始／結束標記']
    bad = ['共用制度缺：' + token for token in SHARED_MUST if token not in shared]
    mark = re.search(r'共用制度開始 source: src/kit v([0-9][0-9.-]*)', shared)
    if not mark:
        bad.append('共用制度開始標記沒有 source 版本（開場 hook 靠它比對上游）')
    elif mark[1] != version:
        bad.append('共用制度版本 v%s 與 VERSION %s 不同' % (mark[1], version))
    return bad


def step_shared_rules(dest):
    agents = read_lf(dest / 'AGENTS.md')
    version = read_lf(ROOT / 'VERSION').strip()
    bad = shared_rules_problems(agents, version)
    shared = shared_rules(agents)
    cases = []
    if not bad:
        for token in SHARED_MUST:
            cases.append(('拿掉 ' + token, agents.replace(token, '')))
        cases.append(('結束標記不見', agents.replace(SHARED_END, '')))
        cases.append(('版本標記與 VERSION 不同', agents.replace('src/kit v' + version, 'src/kit v2000-01-01', 1)))
    for name, text in cases:
        if text == agents or not shared_rules_problems(text, version):
            bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'AGENTS.md 共用制度', '；'.join(bad) if bad else
           '標記成對、%d 條必備條件、版本與 VERSION 相同；%d 個負向測試'
           '（只證明文字在，不證明模型照做；長度由「常態入口預算」量）'
           % (len(SHARED_MUST), len(cases)))


def fake_secrets():
    """每種金鑰格式各一個假值，執行時才拼出來，免得本檔自己被當成含金鑰。"""
    return (('私鑰', '-----BEGIN ' + 'RSA PRIVATE KEY-----'), ('AWS', 'AK' + 'IA' + 'Q' * 16),
            ('GitHub', 'gh' + 'p_' + 'a1' * 18), ('GitHub 細粒度', 'github' + '_pat_' + 'b2' * 21),
            ('OpenAI／Anthropic', 'sk' + '-ant-' + 'c3' * 17), ('Slack', 'xo' + 'xb-' + '1234567890-x'),
            ('Google', 'AI' + 'za' + 'd4' * 17 + 'e'))


def entry_check(checker, root):
    with pushd(root):
        files = [pathlib.Path('HANDOFF.md')] if pathlib.Path('HANDOFF.md').is_file() else []
        snap = [p for p in checker.check_snapshot(files) if '位元組' in p or '行，超過' in p]
        return checker.check_entry() + snap


def step_entry_budget(dest, tmp):
    """常態入口預算（F22、D12）：數字從範本說明讀，部署後的檢查常數與它相同，本 repo 與
    部署成果都在預算內、入口沒有金鑰樣式字串；每一種超出與每種金鑰格式各有反例。"""
    name = '常態入口預算'
    try:
        budget = entry_budget(read_lf(KIT_DOC))
    except ValueError as e:
        record('FAIL', name, str(e))
        return
    checker = product_checker()
    bad = budget_constant_problems(budget, checker)
    for label, root in (('本 repo', ROOT), ('部署成果', dest)):
        bad += ['%s：%s' % (label, p) for p in entry_check(checker, root)]
    if bad:
        record('FAIL', name, '；'.join(bad))
        return
    kit = read_lf(KIT_DOC)
    for label, text in (('預算一節不見', kit.replace('### 常態入口預算', '### 入口')),
                        ('位元組那句改寫', kit.replace('KiB，專案的', 'KB，專案的')),
                        ('同一句寫兩次', kit.replace('- 位元組上限：', '- 位元組上限：共用制度最多 9 KiB，專案的 `AGENTS.md` 全檔最多 9 KiB，`HANDOFF.md` 最多 9 KiB。\n- 位元組上限：'))):
        try:
            entry_budget(text)
            bad.append('負向測試未擋：' + label)
        except ValueError:
            pass
    for label, key in (('check_system 的位元組上限跟範本說明不同', 'SHARED_MAX_BYTES'),
                       ('check_system 的行數上限跟範本說明不同', 'HANDOFF_MAX_LINES')):
        fake = types.SimpleNamespace(**{n: getattr(checker, n) for n, _, _ in BUDGET_CONSTANTS})
        setattr(fake, key, getattr(checker, key) + 1)
        if not budget_constant_problems(budget, fake):
            bad.append('負向測試未擋：' + label)
    if not budget_constant_problems(budget, checker, facts_max=budget['facts_lines'] + 1):
        bad.append('負向測試未擋：開場 hook 行數上限跟範本說明不同')
    agents = read_lf(dest / 'AGENTS.md')
    handoff = read_lf(dest / 'HANDOFF.md')
    claude = read_lf(dest / 'CLAUDE.md')
    long_line = lambda n: 'x' * n + '\n'
    shared_head = agents.index(SHARED_END)
    tail = agents.index('\n', shared_head) + 1
    cases = [
        ('共用制度超過行數', '共用制度', {'AGENTS.md': agents.replace(
            SHARED_END, '-\n' * checker.SHARED_MAX_LINES + SHARED_END)}),
        ('共用制度超過位元組（行數沒超）', '共用制度', {'AGENTS.md': agents.replace(
            SHARED_END, long_line(checker.SHARED_MAX_BYTES) + SHARED_END)}),
        ('全檔超過行數', '全檔', {'AGENTS.md': agents + '-\n' * checker.AGENTS_MAX_LINES}),
        ('全檔超過位元組（共用制度沒超）', '全檔', {'AGENTS.md': agents[:tail] + long_line(
            checker.AGENTS_MAX_BYTES) + agents[tail:]}),
        ('共用制度標記不見', '共用制度標記', {'AGENTS.md': agents.replace(SHARED_END, '')}),
        ('AGENTS.md 不見', 'AGENTS.md 不存在', {'AGENTS.md': None}),
        ('CLAUDE.md 多一行', 'CLAUDE.md', {'CLAUDE.md': claude + '說明\n'}),
        ('CLAUDE.md 不見', 'CLAUDE.md 不存在', {'CLAUDE.md': None}),
        ('HANDOFF.md 超過行數', '行，超過', {'HANDOFF.md': handoff + '\n' * checker.HANDOFF_MAX_LINES}),
        ('HANDOFF.md 超過位元組（行數沒超）', '位元組', {'HANDOFF.md': handoff + long_line(
            checker.HANDOFF_MAX_BYTES)}),
    ]
    for i, (kind, secret) in enumerate(fake_secrets()):
        target = ('AGENTS.md', 'HANDOFF.md', 'CLAUDE.md')[i % 3]
        base = {'AGENTS.md': agents, 'HANDOFF.md': handoff, 'CLAUDE.md': claude}[target]
        cases.append(('%s 金鑰在 %s' % (kind, target), '金鑰', {target: base + secret + '\n'}))
    # 長得像但不是金鑰的字：commit SHA、提到格式名稱、短的 sk- 字樣，都不能誤報
    harmless = handoff + '受驗 commit d1effbd0123456789abcdef0123456789abcdef；別把 github_pat_ 或 AKIA 開頭的值寫進來；sk-learn\n'
    root = tmp / 'entry-budget'
    for label, want, change in cases + [('像金鑰的普通字', None, {'HANDOFF.md': harmless})]:
        shutil.rmtree(root, ignore_errors=True)
        root.mkdir()
        for fname, text in {'AGENTS.md': agents, 'HANDOFF.md': handoff, 'CLAUDE.md': claude, **change}.items():
            if text is not None:
                write_lf(root / fname, text)
        found = entry_check(checker, root)
        if want is None and found:
            bad.append('誤報：%s（%s）' % (label, '；'.join(found)))
        elif want is not None and not any(want in p for p in found):
            bad.append('負向測試未擋：%s（讀到：%s）' % (label, '；'.join(found) or '沒有問題'))
    shutil.rmtree(root, ignore_errors=True)
    shared = shared_rules(agents)
    record('FAIL' if bad else 'OK', name, '；'.join(bad) if bad else
           '數字從範本說明讀（共用制度 %d 行／%d KiB、AGENTS.md %d 行／%d KiB、HANDOFF.md %d 行／%d KiB、'
           'CLAUDE.md %d 行、開場 hook %d 行），check_system 的常數與它相同；部署成果的共用制度 %d 行／%d 位元組、'
           'AGENTS.md %d 行／%d 位元組，本 repo 也在預算內，入口沒有金鑰樣式字串；%d 個負向測試、1 個誤報對照'
           '（金鑰只認 %d 種格式）'
           % (budget['shared_lines'], budget['shared_kib'], budget['agents_lines'], budget['agents_kib'],
              budget['handoff_lines'], budget['handoff_kib'], budget['claude_lines'], budget['facts_lines'],
              len(shared.splitlines()), len(shared.encode('utf-8')), len(agents.splitlines()),
              len(agents.encode('utf-8')), len(cases) + 6, len(fake_secrets())))


def line_key(line):
    return hashlib.sha256(line.strip().encode('utf-8')).hexdigest()[:16]


def skill_split_problems(files, version, whole, baseline):
    """handoff skill 拆檔之後要守的東西（決策書 F22／Q9）。

    files 是 {檔名: 內容}。拆檔最怕三件事，而且都沒有徵兆：入口指向不存在的檔、各檔版本不一
    （同步只寫了一半）、濃縮時把停止條件或理由弄丟。
    """
    missing = [name for name in SKILL_FILES if name not in files]
    if missing:
        return ['缺 skill 檔：' + '、'.join(missing)]
    bad = []
    entry = files['SKILL.md']
    for name in SKILL_FILES[1:]:
        if '`%s`' % name not in entry:
            bad.append('入口沒有指到 ' + name)
    for name in SKILL_FILES:
        if SKILL_DIR + name not in whole:
            bad.append(name + ' 不在 sync_project 的 WHOLE')
        mark = re.search(r'source: src/kit v([0-9][0-9.-]*)', files[name])
        if not mark:
            bad.append(name + ' 缺 source 版本標記')
        elif mark[1] != version:
            bad.append('%s 的版本標記 v%s 與 VERSION %s 不同' % (name, mark[1], version))
    size = sum(len(files[name]) for name in SKILL_ROUTINE)
    if size > SKILL_ROUTINE_LIMIT:
        bad.append('skill 入口＋mode-a.md 共 %d 字元，超過 %d' % (size, SKILL_ROUTINE_LIMIT))
    for name in SKILL_FILES:
        if name not in SKILL_ROUTINE and len(files[name]) > SKILL_FILE_LIMIT:
            bad.append('%s 共 %d 字元，超過每檔上限 %d' % (name, len(files[name]), SKILL_FILE_LIMIT))
    bad.extend('入口缺：' + token for token in ENTRY_MUST if token not in entry)
    bad.extend('mode-a.md 缺：' + token for token in MODE_A_MUST if token not in files['mode-a.md'])
    have = {line_key(line) for text in files.values() for line in text.split('\n') if line.strip()}
    rewritten = baseline['rewritten']
    lost = [key for key in baseline['lines'] if key not in have and key not in rewritten]
    if lost:
        bad.append('拆分前的 SKILL.md 有 %d 行不在任何一個檔、也不在已改寫清單（%s…）' % (len(lost), lost[0]))
    if any(key not in baseline['lines'] or not str(note).strip() for key, note in rewritten.items()):
        bad.append('已改寫清單有不屬於舊文本的行，或沒寫去處')
    return bad


def step_skill_split(dest):
    import sync_project as syncer
    files = {name: read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES
             if (dest / (SKILL_DIR + name)).is_file()}
    version = read_lf(ROOT / 'VERSION').strip()
    baseline = json.loads(read_lf(SPLIT_BASELINE))
    bad = skill_split_problems(files, version, syncer.WHOLE, baseline)
    size = sum(len(files.get(name, '')) for name in SKILL_ROUTINE)

    def mutated(name, text):
        copy = dict(files)
        copy[name] = text
        return copy
    cases = []
    if not bad:
        cases.append(('少一個模式檔', {k: v for k, v in files.items() if k != 'mode-b.md'}, version, syncer.WHOLE, baseline))
        cases.append(('入口不再指到 reasons.md', mutated('SKILL.md', files['SKILL.md'].replace('`reasons.md`', '理由檔')),
                      version, syncer.WHOLE, baseline))
        cases.append(('模式檔不在 WHOLE', files, version,
                      tuple(rel for rel in syncer.WHOLE if not rel.endswith('mode-a-stop.md')), baseline))
        cases.append(('只有一個檔的版本標記不同',
                      mutated('mode-0.md', files['mode-0.md'].replace('src/kit v' + version, 'src/kit v2000-01-01', 1)),
                      version, syncer.WHOLE, baseline))
        cases.append(('模式檔沒有版本標記',
                      mutated('reasons.md', files['reasons.md'].replace('source: src/kit v', 'from v', 1)),
                      version, syncer.WHOLE, baseline))
        cases.append(('入口灌到超過上限', mutated('SKILL.md', files['SKILL.md'] + '字' * (SKILL_ROUTINE_LIMIT - size + 1)),
                      version, syncer.WHOLE, baseline))
        for token in ENTRY_MUST:
            cases.append(('入口拿掉 ' + token, mutated('SKILL.md', files['SKILL.md'].replace(token, '')),
                          version, syncer.WHOLE, baseline))
        for token in MODE_A_MUST:
            cases.append(('mode-a.md 拿掉 ' + token, mutated('mode-a.md', files['mode-a.md'].replace(token, '')),
                          version, syncer.WHOLE, baseline))
        # 理由檔少一行（任挑「反例」裡的一條）：覆蓋率必須擋下，理由可以搬不能消失。
        victim = next((line for line in files['reasons.md'].split('\n') if line.startswith('- ❌ 開工沒 fetch')), '')
        cases.append(('理由檔刪掉一條反例', mutated('reasons.md', files['reasons.md'].replace(victim + '\n', '', 1) if victim else files['reasons.md']),
                      version, syncer.WHOLE, baseline))
        cases.append(('理由檔超過每檔上限', mutated('reasons.md', files['reasons.md'] + '經' * SKILL_FILE_LIMIT),
                      version, syncer.WHOLE, baseline))
        ghost = dict(baseline, rewritten=dict(baseline['rewritten'], **{'0' * 16: '憑空多一筆'}))
        cases.append(('已改寫清單混進不存在的行', files, version, syncer.WHOLE, ghost))
        unexplained = dict(baseline, rewritten={key: '' for key in baseline['rewritten']})
        cases.append(('已改寫清單沒寫去處', files, version, syncer.WHOLE, unexplained))
    for name, *args in cases:
        if not skill_split_problems(*args):
            bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'skill 拆分', '；'.join(bad) if bad else
           '%d 個檔齊全、同版本、都在同步清單；入口＋mode-a.md %d／%d 字元、其他每檔不超過 %d 字元；入口 %d 條、mode-a %d 條必備句；'
           '拆分前 %d 行逐字留存、%d 行列為已改寫；%d 個負向測試（不代表模型會去讀模式檔）'
           % (len(SKILL_FILES), size, SKILL_ROUTINE_LIMIT, SKILL_FILE_LIMIT, len(ENTRY_MUST), len(MODE_A_MUST),
              len(baseline['lines']) - len(baseline['rewritten']), len(baseline['rewritten']), len(cases)))


RULE_MAP_HEAD = '## 規則 → 理由在哪（對照表）'
RULE_MAP_SOURCES = ('SKILL.md', 'mode-a.md', 'mode-a-stop.md', 'mode-b.md', 'mode-0.md', 'env.md')
RULE_MAP_WORDS = ('本段內文', '沒有寫下理由', '分節標題')
RULE_MAP_OUTSIDE = ('docs/rationale.md',)  # 共用規則的理由搬到部署文件，右欄指得到它的段落


def skill_headings(text):
    """## 與 ### 段落標題，略過圍欄裡的（mode-b.md 的 HANDOFF 範本也有 ## 標題）。"""
    heads, fence = [], None
    for line in text.split('\n'):
        run = re.match(r'(`{3,})', line)
        if run:
            if fence is None:
                fence = run[1]
            elif line.strip() == fence:
                fence = None
            continue
        if fence is None and re.match(r'#{2,3} ', line):
            heads.append(line.split(' ', 1)[1].strip())
    return heads


def rule_map_problems(files):
    """reasons.md 的對照表要涵蓋入口與四個模式檔的每個段落（決策書 Q17 (b)）。

    只查涵蓋與指向：左欄每個段落都在、沒有多出不存在的段落；右欄指到的段落真的存在
    （skill 自己的檔，或 `docs/rationale.md` 的「共用規則 N」段），或是三個固定字樣之一。
    理由寫得對不對，這裡看不出來。
    """
    reasons = files.get('reasons.md', '')
    if RULE_MAP_HEAD not in reasons:
        return ['reasons.md 沒有「規則 → 理由在哪」對照表']
    section = reasons.split(RULE_MAP_HEAD, 1)[1].split('\n## ', 1)[0]
    heads = {name: skill_headings(files.get(name, ''))
             for name in RULE_MAP_SOURCES + ('reasons.md',) + RULE_MAP_OUTSIDE}
    rows, bad = {}, []
    for line in section.split('\n'):
        if not line.startswith('| ') or line.startswith('| 規則（'):
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split(' | ')]
        if len(cells) != 2:
            bad.append('對照表格式不對：' + line[:40])
            continue
        if cells[0] in rows:
            bad.append('對照表重複列：' + cells[0])
        rows[cells[0]] = [item.strip() for item in cells[1].split('<br>') if item.strip()]
    for name in RULE_MAP_SOURCES:
        for head in heads[name]:
            if '%s § %s' % (name, head) not in rows:
                bad.append('對照表缺：%s § %s' % (name, head))
    for left, targets in rows.items():
        name, _, head = left.partition(' § ')
        if name not in RULE_MAP_SOURCES or head not in heads[name]:
            bad.append('對照表左欄指到不存在的段落：' + left)
        if not targets:
            bad.append('對照表沒寫理由在哪：' + left)
        for target in targets:
            if target in RULE_MAP_WORDS:
                continue
            name, sep, head = target.partition(' § ')
            if (not sep or name not in heads or head not in heads[name]
                    or '## ' + head == RULE_MAP_HEAD):
                bad.append('對照表右欄指到不存在的段落：' + target)
    return bad


def step_skill_rule_map(dest):
    files = {name: read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES
             if (dest / (SKILL_DIR + name)).is_file()}
    files.update({rel: read_lf(dest / rel) for rel in RULE_MAP_OUTSIDE if (dest / rel).is_file()})
    bad = rule_map_problems(files)
    rows = sum(len(skill_headings(files.get(name, ''))) for name in RULE_MAP_SOURCES)

    def mutated(name, old, new):
        copy = dict(files)
        if old not in copy[name]:
            return None
        copy[name] = copy[name].replace(old, new, 1)
        return copy
    cases = []
    if not bad:
        a2_row = '| mode-a.md § A2 站對分支 | mode-a-stop.md § A2 站對分支 |\n'
        cases = [
            ('少一列', mutated('reasons.md', a2_row, '')),
            ('模式檔段落改名', mutated('mode-b.md', '### B8 發布', '### B8 發佈')),
            ('入口多一段沒列', mutated('SKILL.md', '## 全程禁令', '## 新規則\n\n## 全程禁令')),
            ('右欄指錯段落', mutated('reasons.md', a2_row, a2_row.replace('§ A2 站對分支 |\n', '§ A2 換分支 |\n'))),
            ('右欄空白', mutated('reasons.md', a2_row, '| mode-a.md § A2 站對分支 |  |\n')),
            ('重複列', mutated('reasons.md', a2_row, a2_row * 2)),
            ('右欄指到對照表自己', mutated('reasons.md', a2_row, a2_row.replace(
                'mode-a-stop.md § A2 站對分支 |', 'reasons.md § 規則 → 理由在哪（對照表） |'))),
            ('沒有對照表', mutated('reasons.md', RULE_MAP_HEAD, '## 別的標題')),
            ('理由檔的段落改名', mutated('docs/rationale.md', '### 共用規則 13：',
                                   '### 共用規則十三：')),
            ('理由檔不在', {k: v for k, v in files.items() if k not in RULE_MAP_OUTSIDE}),
        ]
        for name, copy in cases:
            if copy is None or not rule_map_problems(copy):
                bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', 'skill 規則對照表', '；'.join(bad) if bad else
           'reasons.md 對照表涵蓋入口與四個模式檔共 %d 個段落，右欄都指到存在的段落（含 '
           '`docs/rationale.md` 的共用規則段）；%d 個負向測試'
           '（只查涵蓋與指向，不判斷理由寫得對不對）' % (rows, len(cases)))
