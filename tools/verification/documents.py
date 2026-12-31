"""本 repo 自己的文件、交接快照、封存與版本更替的檢查。"""
import difflib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from verification.common import (
    ARCHIVE_DIR, git, GIT_ENV, kit_text, product_checker, pushd, read_lf, record, REPO_SKIP, ROOT, RUN, run,
    SHARED_END, SHARED_START, skill_text, write_lf,
)
from verification.hooks import (REPO_AG_WRAP, REPO_PRE_PUSH_HOOK, REPO_START_HOOK, REPO_TURN_HOOK, REPO_WIRING,
                                repo_wiring_problems)


def crlf_count(path):
    data = path.read_bytes()
    return data.count(b'\r\n')


REPO_HANDOFF_HEADINGS = ('任務目標', 'Git 狀態', '目前進度', '未完成／下一步',
                         '地雷與注意事項', 'repo 外成果', '專案驗證與期望快照', '懸置事項（AI 勿自行處理）')
REPO_HANDOFF_STALE = (
    r'Codex\s*接線從來沒真的跑過',
    r'Codex\s*這一面還沒有\s*bash\s*解析的解法',
    r'新發現、還沒處理.{0,80}ZIP_README',
)


def repo_handoff_rule_problems(text):
    flat = re.sub(r'\s+', ' ', text.replace('`', '').replace('**', ''))
    patterns = (r'每輪只維護.{0,45}兩欄', r'每輪一定要維護的只有.{0,45}兩欄',
                r'HANDOFF\.md.{0,12}只當.{0,15}標記的載體',
                r'本 repo 沒有\s*HANDOFF\.md',
                r'本 repo 刻意沒有\s*HANDOFF\.md', r'接線在、但還沒真的跑過')
    return ['交接入口仍有舊規則：' + pattern for pattern in patterns if re.search(pattern, flat)]


def repo_handoff_problems(text, version):
    """本 repo 的交接快照：部署後 check_system.py 的快照與「工作中」檢查（同一份函式，F46），
    加上本 repo 才有的：骨架版本要等於 VERSION、章節不能是空的、已知已完成的待辦不得復活。

    2026-11-01：舊快照凍結三輪但全數驗證通過；後兩項只查已知回歸，不聲稱理解所有待辦。
    """
    if text is None:
        return ['HANDOFF.md 不存在']
    checker = product_checker()
    with tempfile.TemporaryDirectory() as raw, pushd(raw):
        write_lf(pathlib.Path('HANDOFF.md'), text)
        files = [pathlib.Path('HANDOFF.md')]
        problems = checker.check_snapshot(files) + checker.check_busy_field(files)[1]
    problems += repo_handoff_rule_problems(text)
    matches = re.findall(r'^- \*\*骨架版本\*\*：(.+)$', text, re.M)
    if len(matches) != 1 or matches[0].strip() != '`' + version + '`':
        problems.append('HANDOFF 骨架版本要有且只有一列，而且等於 VERSION')
    for heading in REPO_HANDOFF_HEADINGS:
        body = re.findall(r'^## ' + re.escape(heading) + r'\n(.*?)(?=^## |\Z)', text, re.M | re.S)
        if len(body) == 1 and not body[0].strip():
            problems.append('交接章節是空的：' + heading)
    flat = re.sub(r'\s+', ' ', text.replace('`', '').replace('**', ''))
    problems.extend('已完成待辦復活：' + p for p in REPO_HANDOFF_STALE if re.search(p, flat))
    return problems


REPO_REGION_FILES = ('.gitignore', '.gitattributes')


def repo_region_problems(rel, authority, current):
    """本 repo 的 rel 跟範本的產生區段逐字相同時回傳空清單（2026-12-08）。"""
    import sync_project as sp
    new, _, err = sp.merge_all_regions(authority, current, rel)
    if err or new != current:
        return ['%s 的產生區段跟範本不同%s：改範本後要手動重貼' % (rel, '（%s）' % err if err else '')]
    return []


def step_repo_regions():
    title = '本 repo 的產生區段'
    problems = []
    for rel in REPO_REGION_FILES:
        authority = read_lf(ROOT / 'src/kit/files' / (rel + '.tmpl'))
        current = read_lf(ROOT / rel)
        problems.extend(repo_region_problems(rel, authority, current))
        first = current.split('\n', 2)
        cases = (('區段內改一個字', current.replace('\n* text=auto', '\n* text=AUTO', 1)
                  if rel == '.gitattributes' else current.replace('\n.env\n', '\n.envx\n', 1)),
                 ('拿掉標記', '\n'.join(first[1:])))
        for name, mutated in cases:
            if mutated == current:
                problems.append('%s 負向測試沒有改到內容：%s' % (rel, name))
            elif not repo_region_problems(rel, authority, mutated):
                problems.append('%s 負向測試未擋住：%s' % (rel, name))
    record('FAIL' if problems else 'OK', title, '；'.join(problems) if problems else
           '%s 標記之間跟範本逐字相同；%d 個負向測試' % ('、'.join(REPO_REGION_FILES), 2 * len(REPO_REGION_FILES)))


def step_repo_handoff():
    handoff = ROOT / 'HANDOFF.md'
    text = handoff.read_text(encoding='utf-8') if handoff.is_file() else None
    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    problems = repo_handoff_problems(text, version)
    for name in ['AGENTS.md', 'ARCHITECTURE.md', 'README.md', '.claude/hooks/repo-git-check.sh'] + \
            [p.relative_to(ROOT).as_posix() for p in recipe_files()]:
        problems.extend(name + '：' + p for p in
                        repo_handoff_rule_problems((ROOT / name).read_text(encoding='utf-8')))
    # 固定的有效基線讓負向測試不依賴實際快照的待辦內容或工作中／已交棒狀態。
    control = '\n'.join('- **%s**：%s' % (label, value) for label, value in (
        ('交接時間', '2026-11-01 23:18（+08）'), ('交棒者', 'Codex'),
        ('工作分支', '無。'), ('工作中', '無（已交棒）'), ('驗證指令', '`python3 tools/verify_state.py`'),
        ('骨架版本', '`' + version + '`')))
    control += '\n' + '\n'.join('## ' + h + '\n無。\n' for h in REPO_HANDOFF_HEADINGS)
    cases = (
        ('整份缺失', None),
        ('版本落後', control.replace('`' + version + '`', '`2000-01-01`')),
        ('只剩標記', '- **工作中**：無（已交棒）\n'),
        ('缺待辦章節', control.replace('## 未完成／下一步\n無。\n', '')),
        ('空待辦章節', control.replace('## 未完成／下一步\n無。', '## 未完成／下一步\n')),
        ('工作中欄位重複', control + '\n- **工作中**：無（已交棒）'),
        ('超過行數', control + '\n' * 81),
        ('驗收舊待辦', control + '\nCodex 接線從來沒真的跑過。'),
        ('啟動器舊待辦', control + '\nCodex 這一面還沒有 `bash` 解析的解法。'),
        ('ZIP 舊待辦', control + '\n新發現、還沒處理：`ZIP_README` 有過期斷言。'),
    )
    if repo_handoff_problems(control, version):
        problems.append('有效快照被誤擋')
    busy = control.replace('無（已交棒）', '`desk` ／ `Codex CLI` ／ `session`，2026-11-01 開工')
    if repo_handoff_problems(busy, version):
        problems.append('工作中快照被誤擋')
    for name, mutated in cases:
        if mutated == control or not repo_handoff_problems(mutated, version):
            problems.append('負向測試未擋住：' + name)
    rules = ('每輪只維護「待續分支」與「工作中」兩欄。',
             '每輪一定要維護的只有「待續分支」與「工作中」兩欄。',
             'HANDOFF.md 只當「工作中」標記的載體。',
             '本 repo 沒有 HANDOFF.md。', '本 repo 刻意沒有 HANDOFF.md 與 hooks。',
             '接線在、但還沒真的跑過。')
    for old in rules:
        if not repo_handoff_rule_problems(old):
            problems.append('負向測試未擋住入口舊規則：' + old)
    if problems:
        record('FAIL', '本 repo 交接狀態', '；'.join(problems))
        return False
    record('OK', '本 repo 交接狀態',
           '快照必要欄位、≤80 行、版本一致、已知舊待辦與入口規則；%d 個負向測試通過'
           % (len(cases) + len(rules)))
    return True


# 規則的理由在理由檔，入口只留連結；「保留每條規則的為什麼」（操作食譜 verifier-change「新增或改規則」）不能只靠自律：
# 規則沒有理由連結、連結指不到段落、或段落是空的，都要擋。連結從各自的位置算相對路徑：
# AGENTS.md 寫 docs/rationale.md#x，操作食譜寫 ../../../docs/rationale.md#x。
REASON_FILE = 'docs/rationale.md'


def reason_link_re(target):
    return re.compile(r'\]\(' + re.escape(target) + r'#([A-Za-z0-9-]+)\)')


REASON_LINK = reason_link_re(REASON_FILE)
# 2026-11-21（v3 Q58）：AGENTS 分成共用與專用兩大段，規則各自編號；共用規則在標記之間、塗白不查，
# 要逐條連理由的是「### 專用規則」。
# 2026-12-07 起本 repo 的偏離放在「### 例外」，每項同樣要連理由。
# 這兩節是 AGENTS 範本的固定結構，一定逐條查。其他節不靠節名認：一節裡只要有一條項目自帶理由連結，
# 那一節就是逐條附理由的寫法，每一條都要有（例如 kit-change 的坑）。節名怎麼改都照樣查；
# 要讓一節不再逐條查，得把每一條的連結都拿掉，而不是改個標題就悄悄失效。
REASON_ITEM_SECTIONS = ('專用規則', '例外')
# 「按需讀取」是「什麼時候 → 讀哪份」的索引表（原則草稿第 4 節），不要求理由連結；但這一節只能有表格列，
# 夾帶一句規則就照一般章節要求理由連結，免得規則躲進索引逃掉理由連結。
# 2026-12-07 起本 repo 叫「按需讀取」（11-24 定的名稱）；範本改名前仍叫「按需讀取」，兩個都認。
REASON_INDEX_SECTIONS = ('按需讀取', '按需讀取')
REASON_MIN_BODY = 40
# 2026-12-08（Q66）：維護手冊拆成 .claude/skills/ 底下的操作食譜，同一套理由連結檢查；
# 食譜的 ## 是固定的四段、### 是「坑」底下的細目，切到 ###。
RECIPE_DIR = '.claude/skills'
CONTRIB_REASON = '../../../docs/rationale.md'
CONTRIB_LINK = reason_link_re(CONTRIB_REASON)


def recipe_files():
    """本 repo 的操作食譜（每份的入口與子檔），依路徑排序。"""
    return sorted((ROOT / RECIPE_DIR).glob('*/*.md'))


def blank_shared_copy(text):
    """本 repo AGENTS.md 裡的共用制度是範本的逐字副本（2026-11-14 使用者決定貼入）：
    它連到部署後才存在的 skill 路徑、章節也沒有本 repo 的理由連結，這兩項檢查跳過它，
    改由 shared_copy_problems 要求它跟範本逐字相同。行數保留，錯誤行號才對得上。

    2026-11-21（v3 Q58）：共用規則與專用規則分開編號，專用規則在結束標記後自己的「### 專用規則」，
    不再接在共用規則底下，所以標記之間整段塗白（取代 Q56 留最後一個標題的做法）。"""
    if text.count(SHARED_START) != 1 or text.count(SHARED_END) != 1:
        return text
    a = text.rfind('\n', 0, text.index(SHARED_START)) + 1
    b = text.index(SHARED_END) + len(SHARED_END)
    if b <= a:
        return text
    return text[:a] + '\n' * text[a:b].count('\n') + text[b:]


def shared_copy_problems(agents, template):
    """本 repo AGENTS.md 的共用制度副本：要剛好一份，而且跟範本逐字相同。"""
    def block(text):
        if text.count(SHARED_START) != 1 or text.count(SHARED_END) != 1:
            return None
        a = text.rfind('\n', 0, text.index(SHARED_START)) + 1
        b = text.index(SHARED_END) + len(SHARED_END)
        return text[a:b] if b > a else None
    want, have = block(template), block(agents)
    if want is None:
        return ['範本找不到共用制度']
    if have is None:
        return ['本 repo AGENTS.md 沒有剛好一份共用制度（全域 handoff skill 指向它）']
    if have != want:
        return ['本 repo AGENTS.md 的共用制度跟範本不同：改完範本要手動重貼（sync_project 拒絕本 repo）']
    return []


def section_items(body):
    """一節內文裡的清單項目（`- ` 或 `N. ` 開頭，含縮排的續行），每項是一串行。"""
    items, current = [], None
    for line in body.split('\n'):
        if re.match(r'(- |\d+\. )', line):
            current = [line]
            items.append(current)
        elif current is not None and line.startswith(' '):
            current.append(line)
        else:
            current = None
    return items


def item_link_heading(text, link):
    """text 裡第一個「有項目自帶理由連結」的 ### 節的標題行；沒有就回 None。負向測試用它找節，不寫死節名。"""
    heads = list(re.finditer(r'(?m)^### .*$', text))
    for k, m in enumerate(heads):
        body = text[m.end():heads[k + 1].start() if k + 1 < len(heads) else len(text)]
        body = re.split(r'(?m)^#{1,2} ', body, 1)[0]
        if any(link.search('\n'.join(item)) for item in section_items(body)):
            return m.group(0)
    return None


def reason_link_problems(agents, reasons, link=REASON_LINK, depth=3, need=('專用規則',)):
    """agents／reasons：兩份文件的全文 → 問題清單。link：從規則檔的位置連到理由檔的連結樣式。

    depth：切到第幾級標題。AGENTS 是「## 大段／### 節」（v3 Q58），切到 ###；只放小節、
    自己沒有內文的大段標題是容器，不算一節。操作食譜的 ## 是四段、### 是「坑」底下的細目，同樣傳 3。
    need：一定要有的規則節。拿掉「### 專用規則」標題，規則就混進別節、不再逐條查理由。"""
    problems = []
    agents = blank_shared_copy(agents)
    bodies = {}
    chunks = re.split(r'(?m)^<a id="([A-Za-z0-9-]+)"></a>\s*$', reasons)
    for anchor, body in zip(chunks[1::2], chunks[2::2]):
        if anchor in bodies:
            problems.append('理由檔的錨點重複：' + anchor)
        text = '\n'.join(l for l in body.split('\n') if not l.startswith('## '))
        bodies[anchor] = text.strip()
    if not bodies:
        problems.append('理由檔沒有任何錨點')
    used = set()
    heads = list(re.finditer(r'(?m)^(#{2,%d}) (.*)$' % depth, agents))
    if not heads:
        problems.append('AGENTS.md 沒有任何章節')
    titles = [m.group(2).strip() for m in heads]
    for name in need:
        if not any(title.startswith(name) for title in titles):
            problems.append('找不到「%s」一節' % name)
    for k, m in enumerate(heads):
        title = titles[k]
        body = agents[m.end():heads[k + 1].start() if k + 1 < len(heads) else len(agents)]
        if not body.strip() and k + 1 < len(heads) and len(heads[k + 1].group(1)) > len(m.group(1)):
            continue
        found = link.findall(body)
        used.update(found)
        index_only = (any(title.startswith(name) for name in REASON_INDEX_SECTIONS)
                      and all(not l.strip() or l.lstrip().startswith('|') for l in body.split('\n')))
        if not found and not index_only:
            problems.append('章節沒有理由連結：' + title)
        items = section_items(body)
        strict = any(title.startswith(name) for name in REASON_ITEM_SECTIONS)
        if not strict and not any(link.search('\n'.join(item)) for item in items):
            continue
        if not items:
            problems.append('章節沒有任何規則項目：' + title)
        for item in items:
            if not link.search('\n'.join(item)):
                problems.append('規則沒有理由連結（%s）：%s' % (title, item[0][:30]))
    for anchor in sorted(used):
        if anchor not in bodies:
            problems.append('理由連結指不到段落：#' + anchor)
        elif len(bodies[anchor]) < REASON_MIN_BODY:
            problems.append('理由段落是空的或過短：#' + anchor)
    return problems


def append_to_section(text, heading, line):
    """在 heading（含 `## `／`### `）那一節的最後加一行；那一節不必是全檔最後一節
    （2026-11-20，索引節放在它後面）。下一個任何層級的標題就是節尾（v3 Q58）。"""
    start = text.find('\n' + heading + '\n')
    if start < 0:
        return text
    nxt = re.search(r'(?m)^#{1,6} ', text[start + len(heading) + 2:])
    end = len(text) if nxt is None else start + len(heading) + 2 + nxt.start() - 1
    return text[:end].rstrip('\n') + '\n' + line + '\n' + text[end:]


def step_reason_links():
    title = '規則理由連結'
    agents = read_lf(ROOT / 'AGENTS.md')
    path = ROOT / REASON_FILE
    reasons = read_lf(path) if path.is_file() else ''
    problems = reason_link_problems(agents, reasons)
    # 做某件事才需要的做法在操作食譜，同一套理由連結檢查。
    recipes = {p.relative_to(ROOT).as_posix(): read_lf(p) for p in recipe_files()}
    if not recipes:
        problems.append(RECIPE_DIR + ' 底下沒有操作食譜')
    for name, text in recipes.items():
        problems.extend(name + '：' + p for p in
                        reason_link_problems(text, reasons, CONTRIB_LINK, depth=3, need=()))
    contributing = next((t for t in recipes.values() if '#copy-1)' in t), '')
    if recipes and not contributing:
        problems.append('找不到含副本坑的操作食譜，負向測試無從建立')
    template = read_lf(ROOT / 'src/kit/files/AGENTS.md.tmpl')
    problems.extend(shared_copy_problems(agents, template))
    copy_cases = (
        ('共用制度副本被改一個字', agents.replace('### 共用規則', '### 共用規矩', 1)),
        ('共用制度副本被拿掉', agents.replace(SHARED_END, '', 1)),
    )
    for name, mutated in copy_cases:
        if mutated == agents:
            problems.append('負向測試沒有改到內容：' + name)
        elif not shared_copy_problems(mutated, template):
            problems.append('負向測試未擋住：' + name)
    if reason_link_problems(agents.replace(SHARED_END, '', 1), reasons) == reason_link_problems(agents, reasons):
        problems.append('負向測試未擋住：副本標記壞掉時理由連結檢查仍跳過那幾節')
    first = REASON_LINK.search(agents.split('\n### 專用規則', 1)[-1])
    rule = '](%s#%s)' % (REASON_FILE, first.group(1)) if first else None
    anchor = '<a id="%s"></a>' % first.group(1) if first else None
    cases = () if not first else (
        ('理由檔不存在', agents, ''),
        ('規則拿掉理由連結', agents.replace('[為什麼' + rule, '', 1), reasons),
        ('連結指向不存在的段落', agents.replace(rule, '](%s#no-such-reason)' % REASON_FILE, 1),
         reasons),
        ('理由段落被清空', agents,
         re.sub(re.escape(anchor) + r'.*?(?=\n<a id=|\Z)', anchor + '\n\n## 空\n', reasons,
                count=1, flags=re.S)),
        ('錨點重複', agents, reasons + '\n' + anchor + '\n\n## 重複\n' + '字' * REASON_MIN_BODY),
        ('整節沒有理由連結', agents + '\n## 新的一節\n\n只有規則，沒有理由。\n', reasons),
        ('新增規則沒有理由', append_to_section(agents, '### 專用規則', '99. 新規則。'), reasons),
        ('新增例外沒有理由', append_to_section(agents, '### 例外', '99. 新例外。'), reasons),
        ('例外改節名後新增例外沒有理由',
         append_to_section(agents.replace('\n### 例外\n', '\n### 偏離\n', 1), '### 偏離', '99. 新例外。'), reasons),
        ('索引節夾帶規則', agents + '\n### 按需讀取\n\n| 什麼時候 | 讀哪份 |\n|---|---|\n\n不要改 X。\n',
         reasons),
        # v3 Q58：空的大段標題只有後面接小節時才算容器；沒有小節的空標題照樣要理由連結。
        ('空的大段標題後面沒有小節', agents + '\n## 空的大段\n\n## 另一個大段\n\n內文。[為什麼](%s#%s)\n'
         % (REASON_FILE, first.group(1)), reasons),
        ('專用規則寫回共用規則底下', agents.replace('\n### 專用規則\n', '\n', 1), reasons),
    )
    pit = item_link_heading(contributing, CONTRIB_LINK) if contributing else None
    if contributing and not pit:
        problems.append('含副本坑的操作食譜找不到逐條附理由的節，負向測試無從建立')
    contrib_cases = () if not pit else (
        ('食譜副本坑拿掉理由連結',
         contributing.replace('[為什麼](%s#copy-1)' % CONTRIB_REASON, '', 1)),
        ('食譜用根目錄的相對路徑連理由',
         contributing.replace('](%s#copy-1)' % CONTRIB_REASON, '](%s#copy-1)' % REASON_FILE, 1)),
        ('食譜新增的坑沒有理由', append_to_section(contributing, pit, '- 新的坑。')),
        # 節名改了照樣逐條查：以前靠節名清單認，改名就悄悄不查（2026-12-15）。
        ('食譜改節名後新增的坑沒有理由',
         append_to_section(contributing.replace('\n' + pit + '\n', '\n' + pit + '（改名）\n', 1),
                           pit + '（改名）', '- 新的坑。')),
        ('食譜整節沒有理由連結', contributing + '\n## 新的一節\n\n只有規則，沒有理由。\n'),
    )
    for name, mutated in contrib_cases:
        if mutated == contributing:
            problems.append('負向測試沒有改到內容：' + name)
        elif not reason_link_problems(mutated, reasons, CONTRIB_LINK, depth=3, need=()):
            problems.append('負向測試未擋住：' + name)
    if not first:
        problems.append('規則一節找不到任何理由連結，負向測試無從建立')
    for name, mutated_agents, mutated_reasons in cases:
        if (mutated_agents, mutated_reasons) == (agents, reasons):
            problems.append('負向測試沒有改到內容：' + name)
        elif not reason_link_problems(mutated_agents, mutated_reasons):
            problems.append('負向測試未擋住：' + name)
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    record('OK', title,
           'AGENTS.md 與 %d 份操作食譜每節、專用規則／例外與任何有項目自帶連結的節每條都連到 %s 的非空段落（不靠節名認）；%d 個負向測試通過'
           '；共用制度副本與範本逐字相同（3 個負向測試）'
           '（只查連結與段落存在，不判斷理由寫得對不對）' % (len(recipes), REASON_FILE, len(cases) + len(contrib_cases)))
    return True


# 2026-11-21（v3 Q58）：共用規則與專用規則各自從 1 編號。沒有前綴的「規則 N」分不出指哪一份，
# 舊的接續編號也會躲在裡面不被發現。
# 經過類的檔寫的是當時的編號，不查：變更紀錄、熱歷史、冷區、實驗紀錄；bootstrap.py 是生成物。
BARE_RULE_REF = re.compile(r'(?<!共用)(?<!專用)規則 ?[0-9]+|規則第 ?[0-9]+ ?條')
BARE_RULE_SKIP = ('CHANGELOG.md', 'docs/history.md', 'archive/', 'experiments/', 'bootstrap.py')
BARE_RULE_SUFFIXES = ('.md', '.py', '.tmpl', '.json', '.sh')


def bare_rule_refs(text):
    """text 裡沒有前綴的規則編號引用。"""
    return [m.group(0) for m in BARE_RULE_REF.finditer(text)]


# F51：改了共用制度或約束文件的 commit，同一個 commit 要改歷史紀錄。約束文件照 AGENTS.md 專用規則 1；
# 路線圖只約束「分期與退出條件」、範本說明只約束第 2 節，所以只比那一段，進度更新不算。
# 訊息寫了「純文字校正」的只列提醒、交人核對；沒寫的算未達成（使用者 2026-12-08 選定）。
HISTORY_FILE = 'docs/history.md'
TEXT_FIX_MARK = '純文字校正'
# 產生區段的開始標記帶範本版本，跳 `VERSION` 時由程式一起改（專用規則 5），不是改規範，比對時不算
# （Q92，使用者 2026-12-14 選定）。只認標記那一行裡的版本號；同一行的其他字、標記以外的內容照樣比。
VERSION_STAMP = re.compile(r'(?m)^(<!-- [^\s]+開始 source: src/kit v)[0-9][0-9.-]*(?= — )')


def md_section(text, head):
    """從 head 那一行到下一個同級或更高的標題（不含）；找不到回空字串。"""
    level = len(head) - len(head.lstrip('#'))
    out, fenced = None, False
    for line in text.split('\n'):
        if out is None:
            if line.strip() == head:
                out = [line]
            continue
        if line.startswith('```'):
            fenced = not fenced          # 圍欄裡的「## 」是範例，不是下一節
        m = None if fenced else re.match(r'(#+) ', line)
        if m and len(m.group(1)) <= level:
            break
        out.append(line)
    return '\n'.join(out or [])


def agents_rules_region(text):
    """本 repo AGENTS.md 的規範部分：共用制度副本、專用規則與例外，到按需讀取為止。"""
    a = text.find(SHARED_START)
    b = min([i for i in (text.find('### 按需讀取'), text.find('### 按需讀取')) if i >= 0] or [len(text)])
    return text[a if a >= 0 else 0:b]


def shared_block(text):
    a, b = text.find(SHARED_START), text.find(SHARED_END)
    return text[a:b] if 0 <= a < b else ''


CONSTRAINT_REGIONS = {
    'docs/design/goal.md': lambda t: t,
    'docs/design/requirements.md': lambda t: t,
    'docs/design/principles.md': lambda t: t,
    'docs/design/implementation.md': lambda t: t,
    'docs/glossary.md': lambda t: t,
    'docs/roadmap.md': lambda t: md_section(t, '### 分期與退出條件'),
    'src/kit/kit.md': lambda t: md_section(t, '## 2. 檔案結構與文件規定'),
    'AGENTS.md': agents_rules_region,
    'src/kit/files/AGENTS.md.tmpl': shared_block,
}
# 這條檢查上線前的 commit，訊息改不了：逐筆核對過是純文字校正才列在這裡，寫明看到什麼。
HISTORY_PAIR_REVIEWED = {
    '0f7cfdbb9c32076db338b21bcb95cfcc7d62c794': '共用規則 2 的「待續分支」改「工作分支」（2026-11-24 已記的名詞改名），'
                                                '路線圖第 16 行誤植一個字元',
    'a10188a4b41f6666cd29bbcdc9dcd6ebb0a78dc2': '刪掉路線圖第 1、16 行誤植的字元',
    '27d31d9d786b455a212a76cba35fd0f31fc651c5': '實施計畫、名詞表只刪經過與修指路（能力表改指來源 capabilities.json）',
    '0f836b1def4beaddcb0b0a614ff38f97bbdd5578': '路線圖兩處需求項次 45／F29 改成 10／F29',
}


def missing_region_files(read, regions=CONSTRAINT_REGIONS):
    """現行約束文件裡切不出約束段落的檔。路線圖與範本說明只比某一節，節名一改就切出空字串，
    改前改後都是空的、比對永遠相同，檢查會悄悄失效；這裡讓它變成看得見的失敗（2026-12-15）。"""
    missing = []
    for path, region in regions.items():
        text = read(path)
        if text is not None and text.strip() and not region(text).strip():
            missing.append(path)
    return missing


def history_pair_findings(repo, regions=CONSTRAINT_REGIONS, reviewed=HISTORY_PAIR_REVIEWED, stamp=VERSION_STAMP):
    """→ (未達成的 commit, 自稱純文字校正待核對的 commit, 沒查成的原因或 None)。

    從歷史紀錄第一次出現的 commit 查起：在那之前沒有成對的檔可改。"""
    def out(*args):
        r = git(list(args), repo)
        return r.stdout if r.returncode == 0 else None
    if out('rev-parse', '--is-shallow-repository') == 'true\n':
        return [], [], '淺層 clone 看不到完整歷史'
    born = (out('log', '--diff-filter=A', '--format=%H', '--', HISTORY_FILE) or '').split()
    if not born:
        return [], [], '%s 還沒進 Git' % HISTORY_FILE
    # 一次 git log 拿每個 commit 改了哪些檔（--full-diff：不只路徑篩選到的那幾個）與訊息，
    # 一次 cat-file --batch 拿要比對的內容；以前每個 commit 開四、五個 git 子程序（2026-12-10）。
    listed = out('log', '--no-merges', '--full-diff', '--name-only', '--format=%x00%H%x00%s%x00%B%x00',
                 'HEAD', '--not', born[-1] + '^@', '--', *regions)
    if listed is None:
        return [], [], 'git log 讀不到 %s 之後的歷史' % HISTORY_FILE
    entries = []
    chunks = listed.split('\0')
    for i in range(1, len(chunks) - 3, 4):
        c, subject, body, names = chunks[i], chunks[i + 1], chunks[i + 2], chunks[i + 3]
        entries.append((c, subject, body, set(n for n in names.split('\n') if n)))
    wanted = [(c, path) for c, _s, _b, files in entries if HISTORY_FILE not in files and c not in reviewed
              for path in regions if path in files]
    blobs = {}
    if wanted:
        specs = [s for c, path in wanted for s in ('%s^:%s' % (c, path), '%s:%s' % (c, path))]
        r = subprocess.run(['git', 'cat-file', '--batch'], cwd=repo, input=''.join(s + '\n' for s in specs).encode('utf-8'),
                           capture_output=True, env=GIT_ENV)
        data, at = r.stdout, 0
        for spec in specs:
            end = data.index(b'\n', at)
            header = data[at:end].split()
            at = end + 1
            if len(header) == 3:
                size = int(header[2])
                blobs[spec] = data[at:at + size].decode('utf-8', errors='replace')
                at += size + 1
            else:
                blobs[spec] = ''
    def norm(text):
        return stamp.sub(r'\1', text) if stamp else text
    bad, noted = [], []
    for c, subject, body, files in entries:
        if HISTORY_FILE in files or c in reviewed:
            continue
        hit = [path for path, region in regions.items() if path in files
               and norm(region(blobs.get('%s^:%s' % (c, path), ''))) != norm(region(blobs.get('%s:%s' % (c, path), '')))]
        if not hit:
            continue
        line = '%s %s（%s）' % (c[:7], subject.strip()[:40], '、'.join(hit))
        (noted if TEXT_FIX_MARK in body else bad).append(line)
    return bad, noted, None


class _QuickSkip(Exception):
    """快速驗證跳過反例區塊用。"""


def step_repo_history_pairs():
    title = '約束文件歷史配對'
    bad, noted, why = history_pair_findings(ROOT)

    def current(path):
        f = ROOT / path
        return read_lf(f) if f.is_file() else None
    missing = missing_region_files(current)
    roadmap_now = current('docs/roadmap.md') or ''
    head = CONSTRAINT_REGIONS['docs/roadmap.md'](roadmap_now).split('\n', 1)[0]
    renamed = {'docs/roadmap.md': roadmap_now.replace(head + '\n', head + '（改名）\n', 1)} if head else {}
    if not head or not missing_region_files(lambda p: renamed.get(p, current(p))):
        missing.append('負向測試未擋住：路線圖約束段落的標題改名')
    # 反例：在暫存 repo 實際 commit，證明每種情況都分得對；停用比對後反例不再被報出（F29）。快速驗證不跑。
    work = pathlib.Path(tempfile.mkdtemp(prefix='repo-history-pairs-'))
    problems = []
    try:
        if not RUN.full:
            raise _QuickSkip
        regions = {'docs/roadmap.md': CONSTRAINT_REGIONS['docs/roadmap.md'],
                   'docs/design/goal.md': CONSTRAINT_REGIONS['docs/design/goal.md']}
        roadmap = '# 路線圖\n\n### 分期與退出條件\n\n期 1。\n\n### 各期進度\n\n進行中。\n'
        (work / 'docs/design').mkdir(parents=True)
        write_lf(work / 'docs/roadmap.md', roadmap)
        mark = '<!-- 共用制度開始 source: src/kit v%s — 到結束標記為止 -->\n'
        write_lf(work / 'docs/design/goal.md', '# 目標\n' + mark % '2026-01-01.1')
        write_lf(work / HISTORY_FILE, '# 歷史紀錄\n')
        git(['init', '-q', '-b', 'main'], work)

        def commit(path, old, new, message, history=False):
            f = work / path
            write_lf(f, read_lf(f).replace(old, new, 1))
            if history:
                write_lf(work / HISTORY_FILE, read_lf(work / HISTORY_FILE) + '- 一筆。\n')
            git(['add', '-A'], work)
            git(['commit', '-qm', message], work)
        git(['add', '-A'], work)
        git(['commit', '-qm', 'baseline'], work)
        commit('docs/design/goal.md', mark % '2026-01-01.1', mark % '2026-01-02', 'version stamp only')
        commit('docs/design/goal.md', mark % '2026-01-02', mark % '2026-01-03' + '夾帶一句。\n', 'stamp with text')
        commit('docs/roadmap.md', '進行中。', '已退出。', 'progress only')
        commit('docs/roadmap.md', '期 1。', '期 1 與期 2。', 'phase with history', history=True)
        commit('docs/design/goal.md', '# 目標\n', '# 目標\n\n新目標。\n', 'goal without history')
        commit('docs/roadmap.md', '期 1 與期 2。', '期 1、期 2。', 'docs: 純文字校正')
        b, n, w = history_pair_findings(work, regions, {})
        if w or len(b) != 2 or not any('goal without history' in l for l in b) or not any('stamp with text' in l for l in b):
            problems.append('只改約束文件（含跳版時夾帶改字）的 commit 沒被列為未達成，或只換版本標記／進度／有歷史的 commit 被誤列：%r' % (b,))
        if not any('version stamp only' in l for l in history_pair_findings(work, regions, {}, None)[0]):
            problems.append('停用版本標記的忽略後，只換標記的 commit 沒被報出——放行不是來自這項忽略')
        if len(n) != 1 or '純文字校正' not in n[0]:
            problems.append('自稱純文字校正的 commit 沒被列為待核對：%r' % (n,))
        target = [l for l in b if 'goal without history' in l]
        sha = git(['rev-parse', 'HEAD~1'], work).stdout.strip()
        if any('goal without history' in l for l in history_pair_findings(work, regions, {sha: 'test'})[0]):
            problems.append('核對清單裡的 commit 仍被報出')
        if history_pair_findings(work, {k: (lambda t: '') for k in regions}, {})[0] and target:
            problems.append('停用比對後反例仍被報出——報告不是來自這項比對')
    except _QuickSkip:
        pass
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if missing:
        problems.append('切不出約束段落（節名改了要一起改 CONSTRAINT_REGIONS，否則這份檔的規範變動不再被比對）：'
                        + '、'.join(missing))
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    if bad:
        record('FAIL', title, '%d 個 commit 改了約束文件或共用制度，同一個 commit 卻沒改 %s；純文字校正要在 commit 訊息寫「%s」：%s'
               % (len(bad), HISTORY_FILE, TEXT_FIX_MARK, '；'.join(bad[:5])))
        return False
    if why:
        record('SKIP', title, why)
        return None
    # 提醒也要寫明反例跑過了：「F29 停用證明」從這裡的文字核對。
    proof = '6 種反例與停用比對的負向測試' if RUN.full else '反例與停用比對在完整驗證'
    if noted:
        record('NOTE', title, '%d 個 commit 自稱純文字校正、沒改 %s，請逐筆核對沒改規範含義：%s；%s'
               % (len(noted), HISTORY_FILE, '；'.join(noted[:5]), proof))
        return True
    record('OK', title, '從 %s 出現起，改了約束文件（路線圖只比分期、範本說明只比第 2 節）或共用制度的 commit '
           '都同時改了它；%d 筆上線前的 commit 逐筆核對過列在 HISTORY_PAIR_REVIEWED；%s'
           % (HISTORY_FILE, len(HISTORY_PAIR_REVIEWED),
              proof))
    return True


def step_rule_refs():
    title = '規則引用有前綴'
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    hits, scanned = [], 0
    for rel in tracked:
        if rel.startswith(BARE_RULE_SKIP) or not rel.endswith(BARE_RULE_SUFFIXES):
            continue
        path = ROOT / rel
        if not path.is_file():
            continue
        scanned += 1
        for n, line in enumerate(read_lf(path).split('\n'), 1):
            hits.extend('%s:%d「%s」' % (rel, n, ref) for ref in bare_rule_refs(line))
    # 樣本在執行時拼出來，本檔自己也在掃描範圍內。
    must_flag = ('見規則' + ' 9', '見規則' + '9', '規則第' + ' 12 條')
    must_pass = ('共用規則 3', '專用規則 8', '規則 N', '每條規則')
    bad = ['負向測試未擋：' + s for s in must_flag if not bare_rule_refs(s)]
    bad += ['誤擋：' + s for s in must_pass if bare_rule_refs(s)]
    if hits or bad:
        record('FAIL', title, '；'.join(bad + ['沒有前綴的規則編號 %d 處：%s' % (len(hits), '、'.join(hits[:8]))]
                                        if hits else bad))
        return False
    record('OK', title, '%d 個現行檔沒有不帶「共用／專用」前綴的規則編號；%d 個負向測試、%d 個放行樣本'
           % (scanned, len(must_flag), len(must_pass)))
    return True

# 歷史紀錄的舊筆與封存的文件不改，寫錯的留在原處。
PAIR_SKIP = ('docs/history.md', 'archive/')


def step_requirement_pairs():
    """「46／F53」這種項次與 ID 併寫的，兩個要在需求表的同一列（改進建議 14）。狀態表的項次由 registry.validate 核對。"""
    from project_bootstrap.registry import PAIR, item_numbers, pair_problems
    title = '需求項次與 ID'
    numbers = item_numbers(read_lf(ROOT / 'docs/design/requirements.md'))
    hits, seen = [], 0
    for rel in run(['git', 'ls-files', '-z', '--', '*.md'], cwd=ROOT).stdout.split('\0'):
        if not rel or rel.startswith(PAIR_SKIP) or not (ROOT / rel).is_file():
            continue
        for n, line in enumerate(read_lf(ROOT / rel).split('\n'), 1):
            seen += len(PAIR.findall(line))
            hits.extend('%s:%d %s' % (rel, n, problem) for problem in pair_problems(line, numbers))
    bad = [] if numbers else ['需求表讀不到任何一列']
    if numbers:
        first = min(numbers, key=numbers.get)
        bad = [] if pair_problems('%d／%s' % (numbers[first] + 1, first), numbers) else ['負向測試未擋：項次差一']
    if hits or bad:
        record('FAIL', title, '；'.join(bad + hits[:8]))
        return False
    record('OK', title, '現行文件併寫的 %d 處都跟需求表同一列；1 個負向測試' % seen)
    return True


# 本 repo 跟部署結構刻意不同的地方（AGENTS.md 例外 1、2，ARCHITECTURE.md「共用結構」）：結構核對報這幾樣不算問題。
REPO_STRUCTURE_OK = (
    '.agents/hooks.json', '.bootstrap/hooks/ag-wrap.sh',
    '.bootstrap/hooks/git-freshness.sh', '.bootstrap/hooks/pre-push-handoff.sh', '.bootstrap/hooks/codex-hook.cmd',
    '.bootstrap/hooks/handoff-turn.sh', '.bootstrap/handoff_turn.py',
    '.bootstrap/handoff.py', '.bootstrap/handoff/', '.claude/skills/handoff/', '.agents/skills/handoff/',
    '.bootstrap/self-check/', 'tools/verify_state.py', 'tools/check_system.py')
REPO_HEADINGS_OK = ()
# 舊筆文字被改、逐筆核對過可以放行的 commit：{完整 hash: 理由}；已推送的 commit 改不掉，只能核對後列在這裡。
HISTORY_EDITS_REVIEWED = {
    '6ff7438f3ca2a88daab0b70a81bcf579189a59fd': '誤把 2026-12-25 一筆的「未驗證」改成已確認，下一個 commit 改回原文（使用者 2026-12-26 同意放行）',
    'be1c5bb4e5b442d429ecbaaee01b304ea9e0c486': '把上面那一筆改回原文，確認結果另補一筆（使用者 2026-12-26 同意放行）',
}
HISTORY_EDITS_LOOKBACK = 30


def history_edit_problems(before, after):
    """歷史紀錄的舊筆有沒有被改掉內容或刪掉。只准兩種改法：換連結網址（搬檔要跟著改）、插入狀態標記
    （插入的字含「取代」或「更正」）；動到任何原有的字都算改了舊筆。"""
    def entries(text):
        return [re.sub(r'\]\([^)]*\)', ']', l) for l in text.split('\n') if l.startswith('- **')]

    def only_marked(old, new):
        steps = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
        return all(kind == 'equal' or kind == 'insert' and re.search('取代|更正', new[c:d])
                   for kind, _a, _b, c, d in steps)
    kept = entries(after)
    known = set(kept)
    return [e for e in entries(before) if e not in known
            and not any(k.split('**')[1] == e.split('**')[1] and only_marked(e, k) for k in kept)]


def repo_structure_problems(checker, files):
    """部署後的結構核對（第 11 項）用在本 repo，扣掉已宣告的差異。"""
    allowed = {'缺必備的 %s（共用結構要每個專案都有）' % rel for rel in checker.REQUIRED_PATHS
               if rel.startswith(REPO_STRUCTURE_OK)}
    allowed |= {'%s 缺段落標題「%s」' % pair for pair in REPO_HEADINGS_OK}
    return [p for p in checker.check_structure(files) if p not in allowed]


def step_repo_documents():
    """孤兒文件、必備文件、項目 ID、歷史紀錄舊筆：部署專案由 check_system.py 第 11、13 項守，本 repo 用同一份函式（F46）。"""
    title = '本 repo 協作文件'
    checker = product_checker()
    roadmap = (ROOT / 'docs/roadmap.md').read_text(encoding='utf-8')
    ids, table_problems = checker.roadmap_table(roadmap)
    with pushd(ROOT):
        files = [p for p in checker.tracked_md() if p.is_file() and not p.as_posix().startswith('src/kit/files/')]
        problems = repo_structure_problems(checker, files) + table_problems
        stray = repo_structure_problems(checker, files + [pathlib.Path('docs/no-such-index-entry.md')])
    problems += ['HANDOFF.md 提到項目 %s，docs/roadmap.md 的項目表沒有這個 ID' % i for i in
                 checker.handoff_unknown_ids((ROOT / 'HANDOFF.md').read_text(encoding='utf-8'), ids)]
    for c in git(['log', '--no-merges', '-%d' % HISTORY_EDITS_LOOKBACK, '--format=%H', '--', HISTORY_FILE], ROOT).stdout.split():
        before = git(['show', c + '^:' + HISTORY_FILE], ROOT)
        if before.returncode or c in HISTORY_EDITS_REVIEWED:
            continue
        lost = history_edit_problems(before.stdout, git(['show', c + ':' + HISTORY_FILE], ROOT).stdout)
        if lost:
            problems.append('%s 改了 %s 的舊筆：%s' % (c[:7], HISTORY_FILE, lost[0][:40]))
    staged = history_edit_problems(git(['show', 'HEAD:' + HISTORY_FILE], ROOT).stdout,
                                   (ROOT / HISTORY_FILE).read_text(encoding='utf-8'))
    problems += ['還沒提交的修改動了 %s 的舊筆：%s' % (HISTORY_FILE, e[:40]) for e in staged[:1]]
    if not any('docs/no-such-index-entry.md' in p for p in stray):
        problems.append('負向測試未擋：孤兒文件')
    if checker.handoff_unknown_ids('先做 I1 與 I99。', {'I1'}) != ['I99']:
        problems.append('負向測試未擋：不存在的項目 ID')
    old = '- **甲**：見[檔](a.md)。\n- **乙**：選 (a)。\n'
    if len(history_edit_problems(old, old.replace('選 (a)', '選 (b)'))) != 1 \
            or len(history_edit_problems(old, '- **甲**：見[檔](a.md)。\n')) != 1:
        problems.append('負向測試未擋：改掉或刪掉舊筆')
    if history_edit_problems(old, old.replace('a.md', 'docs/a.md').replace('**乙**：', '**乙**（已取代 → 丙）：')
                             .replace('選 (a)。', '選 (a)；部分被取代：丙。') + '- **丙**：x\n'):
        problems.append('誤擋：補狀態標記、改連結路徑或往後加一筆')
    if problems:
        record('FAIL', title, '；'.join(problems[:8]))
        return False
    record('OK', title, '必備文件、段落標題、孤兒文件與 HANDOFF 的項目 ID 用部署後的同一份函式查（扣掉例外 1、2 的差異）；'
           '最近 %d 次改 %s 的 commit 沒動舊筆內容；4 個負向測試、1 個放行對照' % (HISTORY_EDITS_LOOKBACK, HISTORY_FILE))
    return True


SOURCE_EXCEPTIONS = (
    ('handoff skill', '.bootstrap/handoff/SKILL.md'),
    ('check_system.py', 'tools/check_system.py'),
)


def source_exception_problems(architecture, source, generated):
    """F46 partial: report declared source reductions, without calling them parity."""
    marker = '> **宣告的內容**：'
    if architecture.count(marker) != 1:
        return ['正式例外宣告缺失或重複']
    declaration = architecture.split(marker, 1)[1].split('\n>\n', 1)[0]
    problems = []
    for label, relative in SOURCE_EXCEPTIONS:
        hits = declaration.count('**`' + label + '`**') + declaration.count('**' + label + '**')
        if hits != 1:
            problems.append('宣告未逐項列出：' + label)
        if (source / relative).exists():
            problems.append('來源已出現既定減項，須重新審查宣告：' + relative)
        if not (generated / relative).is_file():
            problems.append('產物缺少對照項：' + relative)
    return problems


def step_source_exceptions(dest, tmp):
    # 2026-11-20（v3 Q53）：宣告從 ARCHITECTURE 搬到決策書第 4 節 F46 底下；2026-12-07（v4 期 1）
    # 決策書封存，宣告搬到理由檔「這個 repo 是什麼」一段，需求 v4 的 F46 指向那裡。
    architecture = (ROOT / 'docs/rationale.md').read_text(encoding='utf-8')
    problems = source_exception_problems(architecture, ROOT, dest)
    with tempfile.TemporaryDirectory(prefix='source-exception-', dir=str(tmp)) as name:
        source, generated = pathlib.Path(name) / 'source', pathlib.Path(name) / 'generated'
        source.mkdir()
        for label, relative in SOURCE_EXCEPTIONS:
            target = generated / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('fixture', encoding='utf-8')
        if source_exception_problems(architecture, source, generated):
            problems.append('有效例外 fixture 被誤擋')
        for label, relative in SOURCE_EXCEPTIONS:
            head, rest = architecture.split('> **宣告的內容**：', 1)
            declared, tail = rest.split('\n>\n', 1)
            altered_declaration = declared.replace('**`' + label + '`**', '已省略', 1)
            if altered_declaration == declared:
                altered_declaration = declared.replace('**' + label + '**', '已省略', 1)
            altered = head + '> **宣告的內容**：' + altered_declaration + '\n>\n' + tail
            if altered == architecture or not source_exception_problems(altered, source, generated):
                problems.append('宣告負向測試未擋住：' + label)
            (source / relative).parent.mkdir(parents=True, exist_ok=True)
            (source / relative).write_text('fixture', encoding='utf-8')
            if not source_exception_problems(architecture, source, generated):
                problems.append('來源增項負向測試未擋住：' + label)
            (source / relative).unlink()
            (generated / relative).unlink()
            if not source_exception_problems(architecture, source, generated):
                problems.append('產物缺項負向測試未擋住：' + label)
            (generated / relative).write_text('fixture', encoding='utf-8')
    if problems:
        record('FAIL', '來源例外可見性（F46 部分）', '；'.join(problems))
        return
    record('OK', '來源例外可見性（F46 部分）',
           '已宣告例外：' + '；'.join(label + '（來源缺、產物有）' for label, _ in SOURCE_EXCEPTIONS)
           + '；三類負向變異通過；未驗收來源／產物全部同組情境'
           + '（pre-push 2026-11-14 起補裝，改由「本 repo push 前 hook」守）')
FROZEN_ARCHIVES = {
    ARCHIVE_DIR + 'requirements-decision' + '-v2.md': '95277d358a0a09131bc3e85115806f991bf528bd',
}
ARCHIVE_NAMES = ('project-bootstrap-requirements-decision' + '.md',
                 'requirements-decision' + '-v2.md')
# 程式不得引用封存區裡任何檔，所以檔名
# 清單由 Git 追蹤的封存區檔案即時產生，不在這裡列舉（列舉了本檔自己就會引用它們）。索引例外：
# 它的檔名是通用的 README.md，而且是封存區對外的入口。
ARCHIVE_INDEX = ARCHIVE_DIR + 'README.md'
# 經使用者同意、為回溯歷史而讀封存原件的程式。加一筆之前先取得使用者同意，並登記在決策書。
ARCHIVE_READERS = ()
ARCHIVE_CODE_SUFFIXES = ('.py', '.sh', '.cmd', '.json', '.toml', '.tmpl', '.yml', '.lock')
# 新的穩定版本成為權威後，屬於舊版本名稱的一切要刪除、封存或改名（v3 Q47）。
# 版本號是 v 加數字；後面接 .數字 的是工具版本（Claude Code v2.1.277），不算。
VERSION_TOKEN = re.compile(r'(?<![A-Za-z0-9.])[vV]([0-9]+)(?![0-9])(?!\.[0-9])')
# 程式裡用 _ 或 - 黏在識別字或標籤上的版本號（step_vN、vN_report、bootstrap-vN-…）。
VERSION_LABEL = re.compile(r'(?<![A-Za-z0-9])[vV]([0-9]+)(?=[_-][A-Za-z])'
                           r'|(?<=[A-Za-z0-9][_-])[vV]([0-9]+)(?![0-9A-Za-z])(?!\.[0-9])')
ARCHIVED_VERSION = re.compile(r'archive/[vV]([0-9]+)-')
# AGENTS 專用規則 1 連到的需求書與實施計畫：檔名含 requirements／implementation，不寫死檔名。
# 版本號來自檔名（v3 是 project-bootstrap-requirements-decision-vN.md）或檔頭的版本行；
# 2026-12-07 起 v4 的檔名不帶版本號（docs/design/requirements.md），版本只在檔頭「> 版本：N。」。
BOOK_LINK = re.compile(r'\]\(([^)\s#]*requirements[^)\s#]*\.md)\)')
PLAN_LINK = re.compile(r'\]\(([^)\s#]*implementation[^)\s#]*\.md)\)')
# 2026-12-07 起「各期進度」在 AGENTS 連到的路線圖；沒有路線圖連結時退回讀實施計畫。
ROADMAP_LINK = re.compile(r'\]\(([^)\s#]*roadmap[^)\s#]*\.md)\)')
BOOK_VERSION = re.compile(r'^> (?:決策)?版本：([0-9]+)。', re.M)
# 草稿區：還沒生效的新版草稿（D16 可保留；v4 I8 的 D16「草稿與封存區不掃」）。
DRAFT_DIR = re.compile(r'^[vV]([0-9]+)_draft/')


def repo_scanned_files(tracked_files):
    """本 repo 文件檢查要讀的檔：src/kit/ 另有規則，封存區不讀（v3 Q39）。

    bootstrap.py 是 src/kit 的生成結果、刻意保留佔位符，由「安裝程式由來源生成」守，這裡不再查。
    """
    return [p for p in tracked_files if not any(p == s or p.startswith(s) for s in REPO_SKIP)]


class SharedBlanked(type(pathlib.Path())):
    """讀檔時把 AGENTS.md 的共用制度塗白：那一段連到部署後才存在的 skill 路徑。"""

    def read_text(self, *args, **kwargs):
        return blank_shared_copy(super().read_text(*args, **kwargs))


def repo_document_problems(root, checker=None):
    """本 repo 的文件檢查，用部署後 check_system.py 的同一份函式。回傳 (缺檔, 死連結, 缺日期, 殘留佔位符)。"""
    checker = checker or product_checker()
    with pushd(root):
        def keep(path):
            return repo_scanned_files([path.as_posix()]) != []
        mds = [path for path in checker.tracked_md() if keep(path)]
        missing = [path.as_posix() for path in mds if not path.is_file()]
        mds = [SharedBlanked(path) if path.as_posix() == 'AGENTS.md' else path
               for path in mds if path.is_file()]
        others = [path for path in checker.tracked(*checker.PLACEHOLDER_GLOBS)
                  if keep(path) and path.is_file()]
        return (missing, checker.check_links(mds)[1], checker.check_dates(mds),
                checker.check_placeholders(others))


def archive_problems(root, tracked_files, blob_of, frozen=None, readers=None):
    """封存原件逐位元組不變（只看 Git 記的 blob，不開檔），程式與測試不引用封存區的任何檔。"""
    frozen = FROZEN_ARCHIVES if frozen is None else frozen
    readers = ARCHIVE_READERS if readers is None else readers
    problems = []
    names = list(ARCHIVE_NAMES)
    for rel in sorted(tracked_files):
        base = rel.rsplit('/', 1)[-1]
        if rel.startswith(ARCHIVE_DIR) and rel != ARCHIVE_INDEX and base not in names:
            names.append(base)
    for path, expected in sorted(frozen.items()):
        actual = blob_of(path)
        if actual is None:
            problems.append('%s 不在 index：封存原件不能搬走或刪掉' % path)
        elif actual != expected:
            problems.append('%s 的 blob 變了（%s，應為 %s）：封存原件凍結，不改' %
                            (path, actual[:12], expected[:12]))
    for rel in tracked_files:
        if (rel.startswith(ARCHIVE_DIR) or rel in readers
                or not rel.endswith(ARCHIVE_CODE_SUFFIXES)):
            continue
        try:
            text = (root / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for name in names:
            if name in text:
                problems.append('%s 引用封存區的檔（%s）：平常不讀，要回溯歷史先經使用者'
                                '同意，再登記到 ARCHIVE_READERS' % (rel, name))
    return problems


def index_blob(root, path):
    out = git(['ls-files', '-s', '--', path], root).stdout.split()
    return out[1] if len(out) >= 2 else None


def step_self():
    """本 repo 自己的 .md 與設定檔：死連結、日期標頭、殘留佔位符、接線合法。

    本 repo 刻意不裝 `check_system.py`（裝了就成了要同步的副本），改用部署後那支的同一份函式
    換上本 repo 的設定來查（repo_document_problems）。settings.json 壞掉的後果是 SessionStart
    hook 靜默不執行，所以一起查。
    """
    ok = True
    tracked_files = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    # src/kit/ 由「範本由來源生成」照範本的豁免規則查，這裡再查會誤報。
    # 封存區不讀（v3 Q39、Q45）：v2 原件逐位元組凍結，檔內相對連結失效是已宣告例外。
    tracked_files = repo_scanned_files(tracked_files)
    mds = [p for p in tracked_files if p.endswith('.md')]
    missing, dead, undated, holes = repo_document_problems(ROOT)
    # 反例：暫存 repo 裡一份有死連結、沒有日期標頭的文件要被報出來（F29：repo 乾淨時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='self-doc-probe-'))
    try:
        run(['git', 'init', '-q'], cwd=probe)
        (probe / 'docs').mkdir()
        write_lf(probe / 'docs/probe.md', '# probe\n\n[x](no-such-file.md)\n')
        run(['git', 'add', 'docs/probe.md'], cwd=probe)
        _, probe_dead, probe_undated, _ = repo_document_problems(probe)
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    probe_bad = not probe_dead or not probe_undated
    if dead or undated or missing or holes or probe_bad:
        detail = ['反例沒被抓到：死連結或缺日期標頭的文件沒被報出來'] if probe_bad else []
        if missing:
            detail.append('缺檔：%s' % '、'.join(missing[:5]))
        if dead:
            detail.append('死連結 %d 處：%s' % (len(dead), '、'.join(dead[:5])))
        if undated:
            detail.append('缺「最後更新」：%s' % '、'.join(undated))
        if holes:
            detail.append('殘留部署佔位符：%s' % '、'.join(holes[:5]))
        record('FAIL', '本 repo 自己的文件', '；'.join(detail))
        ok = False
    else:
        record('OK', '本 repo 自己的文件',
               '%d 個 .md 無死連結、受管非 Markdown 無殘留部署佔位符，日期標頭齊備'
               '（用部署後 check_system.py 的同一份函式）；1 個反例' % len(mds))

    problems, present = repo_wiring_problems(ROOT)
    # 反例：接線被改成指向部署專案的 git-freshness.sh 要被報出來（F29：接線正確時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='self-wiring-probe-'))
    try:
        for rel in REPO_WIRING + (REPO_START_HOOK, REPO_PRE_PUSH_HOOK, REPO_AG_WRAP, REPO_TURN_HOOK):
            if (ROOT / rel).is_file():
                text = read_lf(ROOT / rel)
                if rel == REPO_WIRING[0]:
                    text = text.replace('repo-git-check.sh', 'git-freshness.sh')
                (probe / rel).parent.mkdir(parents=True, exist_ok=True)
                write_lf(probe / rel, text)
        if not repo_wiring_problems(probe)[0]:
            problems = problems + ['反例沒被抓到：SessionStart 指向 git-freshness.sh 的接線被當成正確']
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if problems:
        record('FAIL', '本 repo 三份接線', '；'.join(problems))
        ok = False
    elif not present:
        record('SKIP', '本 repo 三份接線', '都不存在——開場沒有 git 檢查，接棒全靠人記得')
    else:
        record('OK', '本 repo 三份接線',
               '%s 都是合法 JSON、SessionStart 指向 repo-git-check.sh、PreToolUse 指向 repo-pre-push.sh'
               % '＋'.join(present))
    return ok


def step_archive(tmp):
    """封存原件（v3 Q39）：v2 決策書凍結在 archive/docs/。

    程式與測試不引用封存區的檔（回溯歷史要先經使用者同意並登記到 ARCHIVE_READERS）、
    Git 記的 blob 不變、文件檢查不讀它。三件事都對合成 fixture 跑負向測試：只有真檔案一次
    乾淨，證明不了守門會擋。
    """
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
    problems = archive_problems(ROOT, tracked, lambda path: index_blob(ROOT, path))

    root = tmp / 'archive-fixture'
    (root / 'tools').mkdir(parents=True)
    (root / 'archive/docs').mkdir(parents=True)
    (root / 'docs').mkdir()
    old, new = ARCHIVE_NAMES
    (root / 'tools/ok.py').write_text("BOOK = 'v3.md'\n", encoding='utf-8')
    (root / 'tools/reader.py').write_text("BOOK = '%s'\n" % new, encoding='utf-8')
    (root / 'tools/old.sh').write_text('cat %s\n' % old, encoding='utf-8')
    (root / 'docs/notes.md').write_text('[v2](archive/%s)\n' % new, encoding='utf-8')
    frozen = {ARCHIVE_DIR + new: 'a' * 40}
    files = ['tools/ok.py', 'tools/reader.py', 'tools/old.sh', 'docs/notes.md']
    blobs = {ARCHIVE_DIR + new: 'a' * 40}
    clean = archive_problems(root, ['tools/ok.py', 'docs/notes.md'], blobs.get, frozen, ())
    if clean:
        problems.append('乾淨 fixture 被誤擋：%s' % clean)
    caught = archive_problems(root, files, blobs.get, frozen, ())
    for rel in ('tools/reader.py', 'tools/old.sh'):
        if not any(c.startswith(rel + ' ') for c in caught):
            problems.append('程式引用封存路徑沒被擋：%s' % rel)
    if any(c.startswith('docs/notes.md') for c in caught):
        problems.append('文件提到封存路徑被當成程式引用')
    if archive_problems(root, ['tools/reader.py'], blobs.get, frozen, ('tools/reader.py',)):
        problems.append('已登記（經使用者同意）的讀取者仍被擋')
    # 不在 FROZEN_ARCHIVES 的封存檔一樣不能被程式引用；索引例外。
    other = 'old-' + 'plan.md'
    (root / 'tools/plan.py').write_text("PLAN = '%s'\n" % other, encoding='utf-8')
    (root / 'tools/index.py').write_text("INDEX = 'README.md'\n", encoding='utf-8')
    later = ['tools/plan.py', 'tools/index.py', ARCHIVE_DIR + other, ARCHIVE_INDEX]
    caught = archive_problems(root, later, blobs.get, frozen, ())
    if not any(c.startswith('tools/plan.py ') for c in caught):
        problems.append('程式引用凍結原件以外的封存檔沒被擋')
    if any(c.startswith('tools/index.py ') for c in caught):
        problems.append('封存索引的通用檔名被當成封存檔')
    for label, lookup in (('內容改動', {ARCHIVE_DIR + new: 'b' * 40}.get),
                          ('搬走或刪掉', {}.get)):
        if not archive_problems(root, [], lookup, frozen, ()):
            problems.append('封存原件%s沒被擋' % label)

    # 文件檢查只略過 archive/docs/，不能連帶略過別處的死連結：熱歷史（現在是 docs/history.md）與
    # archive/ 底下其他資料夾的說明檔照常檢查（v3 Q44、Q45）。
    (root / 'docs/history').mkdir(parents=True)
    (root / 'archive/other').mkdir(parents=True)
    (root / 'archive/docs/x.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'archive/other/README.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'docs/history/h.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    (root / 'docs/live.md').write_text('[死](nowhere.md)\n', encoding='utf-8')
    checked = ['archive/other/README.md', 'docs/history/h.md', 'docs/live.md']
    scanned = repo_scanned_files(['archive/docs/x.md'] + checked + ['src/kit/kit.md'])
    with pushd(root):
        dead = product_checker().check_links([pathlib.Path(p) for p in scanned if p.endswith('.md')])[1]
    if (scanned != checked
            or not all(any(d.startswith(p) for d in dead) for p in checked)):
        problems.append('封存區的略過蓋到別處：掃描 %s、死連結 %s' % (scanned, dead))

    if problems:
        record('FAIL', '封存原件', '；'.join(problems))
        return False
    record('OK', '封存原件', '%d 份凍結原件 blob 未變、程式與測試不引用封存區任何檔、文件檢查不讀封存區；'
           '引用／其他封存檔／改動／搬走／略過外溢五種反例都擋下，已登記讀取者與索引放行'
           % len(FROZEN_ARCHIVES))
    return True


def linked_version(agents, pattern):
    """(路徑, 版本號)：AGENTS 裡第一個符合 pattern 的連結；檔名不帶版本號時版本號是 None，沒有連結就 (None, None)。"""
    for link in pattern.finditer(agents):
        numbers = [int(n) for n in VERSION_TOKEN.findall(link.group(1).rsplit('/', 1)[-1])]
        return link.group(1), (max(numbers) if numbers else None)
    return None, None


def current_version(agents, read):
    """(現行版本, 問題)：AGENTS 連到的需求書的版本號（v3 Q47）。

    版本號取檔名或檔頭的版本行（「> 版本：N。」，v3 決策書是「> 決策版本：N。」）；兩邊都有時要相同，
    兩邊都沒有就讀不出版本。2026-12-07 起 v4 的需求檔名不帶版本號，靠檔頭那一行。
    """
    path, number = linked_version(agents, BOOK_LINK)
    if path is None:
        return None, 'AGENTS.md 找不到需求書的連結（檔名含 requirements）'
    try:
        book = read(path)
    except OSError:
        return None, '讀不到 %s' % path
    line = BOOK_VERSION.search(book)
    if line and number is not None and int(line.group(1)) != number:
        return None, '%s 的版本行跟檔名的版本號不同' % path
    if line:
        return int(line.group(1)), ''
    if number is None:
        return None, '%s 的檔名與檔頭都沒有版本號' % path
    return number, ''


def phase_exited(plan, number):
    """路線圖「各期進度」裡第 number 期是否已退出：True／False；找不到表或那一列（含「2–5」這種範圍列）時 None。"""
    section = re.search(r'^#{2,3} 各期進度\s*$(.*?)(?=^#{1,3} |\Z)', plan or '', re.M | re.S)
    if not section:
        return None
    for line in section.group(1).split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and re.match(r'%d(?![0-9–-])' % number, cells[0]):
            return cells[1].startswith('已退出')
    return None


def phase_one_exited(plan):
    """路線圖（2026-12-07 前是實施計畫）「各期進度」裡期 1 是否已退出：True／False；找不到這張表或期 1 那列時 None。

    v4 期 1 開工時 AGENTS 先改指 v4，v3 的約束文件與改讀它們的程式到期 1 退出前才處理；
    舊版名稱掃描據此決定 v3 殘留算過渡中還是殘留（r3 A 項次 51）。
    """
    section = re.search(r'^#{2,3} 各期進度\s*$(.*?)(?=^#{1,3} |\Z)', plan or '', re.M | re.S)
    if not section:
        return None
    for line in section.group(1).split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 2 and re.match(r'1(?![0-9])', cells[0]):
            return cells[1].startswith('已退出')
    return None


def version_name_problems(current, tracked, read_text, pending=None):
    """archive/ 與現行或較新版本的草稿區以外，屬於舊版本名稱的東西（v3 Q47）。文件內文的對照與歷史說明不查。

    給了 pending（一個 list）時是過渡期：只帶上一版（current - 1）版本號的項目放進 pending，不算問題；
    更舊的版本號與對封存資料夾的引用照樣算問題。
    """
    bad = []

    def put(old, message):
        (pending if pending is not None and set(old) == {current - 1} else bad).append(message)

    for rel in tracked:
        if rel.startswith('archive/'):
            continue
        draft = DRAFT_DIR.match(rel)
        if draft and int(draft.group(1)) >= current:
            continue
        old = sorted({int(n) for n in VERSION_TOKEN.findall(rel) if int(n) < current})
        if old:
            put(old, '%s：檔名或資料夾名帶舊版本號 %s' % (rel, '、'.join('v%d' % n for n in old)))
        if not rel.endswith(ARCHIVE_CODE_SUFFIXES):
            continue
        text = read_text(rel)
        for number, line in enumerate((text or '').split('\n'), 1):
            labels = sorted({int(a or b) for a, b in VERSION_LABEL.findall(line)} & set(range(current)))
            if labels:
                put(labels, '%s:%d：識別字或標籤帶舊版本號' % (rel, number))
            if ARCHIVED_VERSION.search(line):
                bad.append('%s:%d：程式引用 archive/ 底下的版本封存資料夾' % (rel, number))
    return bad


def step_version_names(tmp):
    """版本更替（2026-11-18，需求決策書 v3 Q47）。

    新的穩定版本成為權威後，舊版本名稱的檔案、資料夾、程式識別字與對封存版本的引用都要清掉。
    現行版本從 AGENTS 連到的決策書讀，所以換版只要 AGENTS 改連新版，這一項就開始要求清理。
    """
    def read_repo(rel):
        try:
            return (ROOT / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            return None
    problems = []
    pending = []
    exited = None
    agents_text = read_lf(ROOT / 'AGENTS.md')
    current, why = current_version(agents_text, lambda rel: (ROOT / rel).read_text(encoding='utf-8'))
    if current is None:
        problems.append(why)
    else:
        road_path, road_number = linked_version(agents_text, ROADMAP_LINK)
        if road_path is None:
            road_path, road_number = linked_version(agents_text, PLAN_LINK)
        if road_path and road_number in (current, None):
            exited = phase_one_exited(read_repo(road_path))
        tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]
        problems += version_name_problems(current, tracked, read_repo,
                                          pending if exited is False else None)

    # 反例用合成的現行版本 3。版本號一律在執行時拼出來：本檔自己也在掃描範圍內，
    # 寫死的字面值換版後會變成「舊版本名稱」擋住自己。
    def v(n):
        return 'v' + str(n)
    book = 'project-bootstrap-requirements-decision-%s.md' % v(3)
    agents = '唯一需求書是[需求決策書 %s](%s)。' % (v(3), book)
    texts = {book: '> 決策版本：3。2026-11-13 起是現行需求權威\n'}
    if current_version(agents, lambda rel: texts[rel]) != (3, ''):
        problems.append('版本來源：正常的 AGENTS 與決策書讀不出 3')
    for label, a, t in (('AGENTS 沒連決策書', '唯一需求書在別處。', texts),
                        ('決策版本行跟檔名不同', agents, {book: '> 決策版本：4。\n'}),
                        ('決策書讀不到', agents, {})):
        def read(rel, t=t):
            if rel not in t:
                raise OSError(rel)
            return t[rel]
        if current_version(a, read)[0] is not None:
            problems.append('版本來源反例沒被擋：' + label)
    # 過渡：AGENTS 改連草稿區的新版需求檔（沒有「決策版本」行），讀得出新版本號
    draft_book = '%s_draft/requirements_%s.md' % (v(4), v(4))
    if current_version('約束文件是[需求](%s)。' % draft_book, lambda rel: {draft_book: '# 需求\n'}[rel]) != (4, ''):
        problems.append('版本來源：連到草稿區新版需求檔的 AGENTS 讀不出 4')
    # 檔名不帶版本號：版本只在檔頭「> 版本：N。」；沒有那一行就讀不出版本
    plain = '約束文件是[需求](docs/requirements.md)。'
    if current_version(plain, lambda rel: {'docs/requirements.md': '# 需求\n\n> 版本：4。\n'}[rel]) != (4, ''):
        problems.append('版本來源：檔名不帶版本號、檔頭有版本行，讀不出 4')
    if current_version(plain, lambda rel: {'docs/requirements.md': '# 需求\n'}[rel])[0] is not None:
        problems.append('版本來源反例沒被擋：檔名與檔頭都沒有版本號')
    # 期 1 狀態：未開始與進行中算過渡，已退出才從嚴；沒有表或沒有期 1 那列不放寬
    for label, plan, want in (('期 1 併在範圍列', '## 各期進度\n\n| 期 | 狀態 |\n|---|---|\n| 1–5 | 未開始 |\n', False),
                              ('期 1 進行中', '## 各期進度\n\n| 1 接力核心 | 進行中 |\n| 2 跨工具 | 未開始 |\n', False),
                              ('期 1 已退出', '## 各期進度\n\n| 1 接力核心 | 已退出 |\n| 10 其他 | 未開始 |\n', True),
                              ('沒有各期進度', '## 分期\n\n| 1 接力核心 | 已退出 |\n', None),
                              ('只有期 10', '## 各期進度\n\n| 10 其他 | 進行中 |\n', None),
                              ('路線圖的三級標題', '## 目標與分期\n\n### 各期進度\n\n| 1 接力核心 | 進行中 |\n\n## 項目\n\n| 1 接力核心 | 已退出 |\n', False)):
        if phase_one_exited(plan) is not want:
            problems.append('期 1 狀態讀錯：' + label)
    # 反例：檔名、識別字、封存引用；放行：現行與較新的版本、工具版本號、文件內文、封存區本身
    files = {
        'docs/plan-%s.md' % v(2): '', 'docs/plan-%s.md' % v(3): '', 'docs/plan-%s-draft.md' % v(4): '',
        'archive/%s-old/tools/x.py' % v(2): 'def step_%s(): pass\n' % v(2),
        'tools/label.py': 'def step_%s():\n    pass\n' % v(2),
        'tools/temp.py': "PREFIX = 'bootstrap-%s-x'\n" % v(1),
        'tools/ref.py': "OLD = 'archive/%s-x/a.py'\n" % v(1),
        'tools/ok.py': "TOOL = '%s.1.277'\n# %s 時代的做法，見歷史紀錄\nNEW = 'step_%s'\n" % (v(2), v(2), v(3)),
        'docs/history.md': 'step_%s 與 archive/%s-x 是舊名\n' % (v(2), v(1)),
    }
    found = version_name_problems(3, sorted(files), files.get)
    for rel in ('docs/plan-%s.md' % v(2), 'tools/label.py', 'tools/temp.py', 'tools/ref.py'):
        if not any(f.startswith(rel) for f in found):
            problems.append('反例沒被擋：' + rel)
    for rel in ('docs/plan-%s.md' % v(3), 'docs/plan-%s-draft.md' % v(4), 'archive/', 'tools/ok.py',
                'docs/history.md'):
        if any(f.startswith(rel) for f in found):
            problems.append('不該擋的被擋：' + rel)
    # 過渡期與草稿區：現行 4、期 1 未退出時，只帶 3 的列為過渡中；更舊的版本號與封存引用照擋；
    # 現行與較新版本的草稿區不掃，舊版草稿區照擋
    files = {
        'docs/plan-%s.md' % v(3): '', 'docs/plan-%s.md' % v(2): '',
        'tools/now.py': 'def step_%s(): pass\n' % v(3),
        'tools/older.py': 'def step_%s(): pass\n' % v(2),
        'tools/ref.py': "OLD = 'archive/%s-x/a.py'\n" % v(3),
        '%s_draft/%s-notes.md' % (v(4), v(3)): '', '%s_draft/x.md' % v(5): '', '%s_draft/x.md' % v(2): '',
    }
    held = []
    found = version_name_problems(4, sorted(files), files.get, held)
    for rel in ('docs/plan-%s.md' % v(2), 'tools/older.py', 'tools/ref.py', '%s_draft/x.md' % v(2)):
        if not any(f.startswith(rel) for f in found):
            problems.append('過渡期反例沒被擋：' + rel)
    for rel in ('docs/plan-%s.md' % v(3), 'tools/now.py'):
        if not any(f.startswith(rel) for f in held) or any(f.startswith(rel) for f in found):
            problems.append('過渡期沒列為過渡中：' + rel)
    for rel in ('%s_draft/' % v(4), '%s_draft/' % v(5)):
        if any(f.startswith(rel) for f in found + held):
            problems.append('草稿區不該掃：' + rel)
    strict = version_name_problems(4, sorted(files), files.get)
    if not any(f.startswith('docs/plan-%s.md' % v(3)) for f in strict):
        problems.append('期 1 退出後，上一版的殘留沒被擋')

    if problems:
        record('FAIL', '版本更替', '；'.join(problems))
        return False
    transition = ''
    if pending:
        transition = ('；過渡中：實施計畫期 1 未退出，上一版殘留 %d 處（%s 等）留到期 1 退出前清掉'
                      % (len(pending), pending[0]))
    record('OK', '版本更替', '現行版本 v%d（AGENTS 連到的需求書的檔頭版本行或檔名，兩邊都有時一致）；archive/ 與草稿區以外沒有舊版本名稱的'
           '檔案、資料夾或程式識別字，程式不引用版本封存資料夾；版本來源 4 種反例與 3 種正常連結、期 1 狀態 6 種、檔名／識別字／封存引用 4 種、'
           '過渡期與草稿區 8 種案例都照預期，現行與較新版本、工具版本號、文件內文與封存區放行%s' % (current, transition))
    return True


# D16 殘留掃描的另一半：版本號以外的舊名字。舊名從版本更替表（sync_project.py 的 MOVES、
# HANDOFF_RENAMES）讀，再加上整份退役、沒有新名字可搬的檔。文件內文點名舊項目是說明（D16 允許），
# 不查；要查的是檔名與資料夾名、程式（不含註解行）裡的字串，以及任何檔裡的 `source:` 標籤。
RETIRED_NAMES = {'PROJECT-BOOTSTRAP.md': 'v3 的範本單檔；2026-11-18 起由 src/kit 生成，不再存在（專用規則 4）'}
# 要認得舊名才能做事的檔，整份不掃；每一個寫明為什麼。
RESIDUE_HOLDERS = {
    'tools/sync_project.py': '版本更替表本身，要認得舊名才搬得動',
    'tools/build_kit.py': '擋 PROJECT-BOOTSTRAP.md 被放回來',
    'tools/verify_bootstrap.py': '舊版偵測與反例',
    'tools/verification/': '舊版偵測與反例',
    'tests/': '反例',
}
RESIDUE_SKIP = ('archive/', 'docs/history.md', 'CHANGELOG.md', 'bootstrap.py')
RESIDUE_CODE = ('.py', '.sh', '.cmd', '.json', '.toml', '.yml')
RESIDUE_COMMENT = ('#', 'REM', '::', '//')


def retired_names():
    """→ (舊名清單, 退役的資料夾)。從版本更替表讀，免得兩邊各列一份、遲早對不上。"""
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import sync_project
    finally:
        sys.path.pop(0)
    names = [old for old, _ in sync_project.MOVES]
    names += [re.sub(r'^[-#*\s]+|[*：:\s]+$', '', old) for old, _ in sync_project.HANDOFF_RENAMES]
    names += list(RETIRED_NAMES)
    dirs = {os.path.dirname(old) + '/' for old, new in sync_project.MOVES
            if '/' in old and os.path.dirname(old) != os.path.dirname(new)}
    return names, dirs


def residue_findings(tracked, read_text, names, dirs, holders=RESIDUE_HOLDERS):
    """現行區裡版本號以外的舊名字 → 問題清單（每項一行）。封存區、草稿區與歷史紀錄不掃。"""
    label = re.compile(r'source:\s*(?:%s)' % '|'.join(map(re.escape, names)))
    mention = re.compile('|'.join(map(re.escape, names)))
    found = []
    for rel in tracked:
        if rel.startswith(RESIDUE_SKIP) or DRAFT_DIR.match(rel):
            continue
        if rel in names or rel.startswith(tuple(dirs)):
            found.append('%s：檔名或資料夾名是舊名' % rel)
        if rel.startswith(tuple(holders)):
            continue
        code = (rel[:-len('.tmpl')] if rel.endswith('.tmpl') else rel).endswith(RESIDUE_CODE)
        for number, line in enumerate((read_text(rel) or '').split('\n'), 1):
            if label.search(line):
                found.append('%s:%d：source 標籤是舊名' % (rel, number))
            elif code and mention.search(line) and not line.strip().startswith(RESIDUE_COMMENT):
                found.append('%s:%d：程式裡用舊名「%s」' % (rel, number, mention.search(line).group(0)))
    return found


# F53／通則 2：部署文件不引用不部署的東西。部署專案拿不到範本說明、需求、決策紀錄與查核報告，
# 讀到這些編號只會卡住。能機械抓到的部分在範本端擋：所有部署出去的檔都從 src/kit/files 來。
FOREIGN_REFS = (
    ('需求或實施編號', re.compile(r'(?<![A-Za-z0-9_${])[FDI][0-9]{1,2}[ab]?(?![A-Za-z0-9_])')),
    ('決策編號', re.compile(r'(?<![A-Za-z0-9_${])Q[0-9]{1,3}(?![A-Za-z0-9_])')),
    ('查核編號', re.compile(r'(?<![A-Za-z0-9_${])R[0-9]{2}(?![A-Za-z0-9_])|查核報告')),
    ('決策書', re.compile(r'決策書|需求決策')),
    ('範本說明的章節', re.compile(r'部署包第\s*[0-9]+\s*節|範本說明第|見\s*[0-9]+\.[0-9]+|kit\.md')),
)


def foreign_reference_findings(files, read_text, patterns=FOREIGN_REFS):
    found = []
    for rel in files:
        for number, line in enumerate((read_text(rel) or '').split('\n'), 1):
            for kind, pattern in patterns:
                hit = pattern.search(line)
                if hit:
                    found.append('%s:%d：%s「%s」' % (rel, number, kind, hit.group(0)))
                    break
    return found


def step_template_references():
    title = '範本不引用不部署的東西'
    problems = []
    samples = {
        'a.sh': '# 2026-11-12（決策書 Q27）：只看 command\n', 'b.py': '# 查核報告 F04\n',
        'c.md': '遠端驗收見 3.11。\n', 'd.py': '    # R07：不得部分 stage\n', 'e.md': '照 D12 只報事實。\n',
        'ok.sh': 'echo "$F1" "${D2}" F1rst Q&A\nmode-a.md 與 2026-11-12\n', 'ok.md': '版本 v2026-11-14.3，HTTP 401\n',
    }
    found = foreign_reference_findings(sorted(samples), samples.get)
    for rel in ('a.sh', 'b.py', 'c.md', 'd.py', 'e.md'):
        if not any(f.startswith(rel + ':') for f in found):
            problems.append('反例沒被報：' + rel)
    for rel in ('ok.sh', 'ok.md'):
        if any(f.startswith(rel + ':') for f in found):
            problems.append('不該報的被報：%s（%s）' % (rel, [f for f in found if f.startswith(rel)]))
    if foreign_reference_findings(sorted(samples), samples.get, ()):
        problems.append('停用比對後反例仍被報出')
    base = ROOT / 'src/kit/files'
    templates = sorted(p.relative_to(ROOT).as_posix() for p in base.rglob('*.tmpl'))
    found = foreign_reference_findings(templates, lambda rel: read_lf(ROOT / rel))
    if found:
        problems.append('%d 處：%s' % (len(found), '；'.join(found[:5])))
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    record('OK', title, '%d 個範本沒有需求、實施、決策或查核編號，沒有決策書或範本說明的章節（部署專案讀不到它們）；'
           '5 種反例、2 種放行（shell 變數、版本號、狀態碼），停用比對後反例不再報出' % len(templates))
    return True


def step_retired_names():
    """D16：版本號以外的舊名字。v4 生效（路線圖期 5 已退出）前列為提醒，之後從嚴。"""
    title = '版本更替殘留（舊名）'
    names, dirs = retired_names()
    problems = []
    # 反例與放行：檔名、資料夾、程式字串、標籤要報；文件內文、註解、封存與歷史、豁免檔、草稿區不報。
    files = {
        'tools/check_docs.py': '', 'docs/ai-notes/notes.md': '',
        'tools/a.py': "FIELD = '待續分支'\n", 'tools/b.sh': '# 舊名 check_docs.py 已改名\n',
        'docs/c.md': '<!-- source: PROJECT-BOOTSTRAP.md v1 -->\n舊的 ARCHITECT.md 已改名。\n',
        'docs/d.md.tmpl': '說明：ARCHITECT.md 改名了。\n', 'tools/e.py.tmpl': "X = 'ARCHITECT.md'\n",
        'archive/old.py': "X = '待續分支'\n", 'docs/history.md': 'source: PROJECT-BOOTSTRAP.md\n',
        'tools/holder.py': "X = '待續分支'\n", 'v9_draft/x.py': "X = '待續分支'\n",
    }
    found = residue_findings(sorted(files), files.get, names, dirs, {'tools/holder.py': 'test'})
    for want in ('tools/check_docs.py：', 'docs/ai-notes/notes.md：', 'tools/a.py:1', 'docs/c.md:1', 'tools/e.py.tmpl:1'):
        if not any(f.startswith(want) for f in found):
            problems.append('反例沒被報：' + want)
    for rel in ('tools/b.sh', 'docs/c.md:2', 'docs/d.md.tmpl', 'archive/', 'docs/history.md', 'tools/holder.py', 'v9_draft/'):
        if any(f.startswith(rel) for f in found):
            problems.append('不該報的被報：' + rel)
    for label, plan, want in (('期 5 已退出', '## 各期進度\n\n| 5 v4 生效 | 已退出 |\n', True),
                              ('期 5 進行中', '## 各期進度\n\n| 5 v4 生效 | 進行中 |\n', False),
                              ('範圍列 2–5', '## 各期進度\n\n| 2–5 | 未開始 |\n', None)):
        if phase_exited(plan, 5) is not want:
            problems.append('期 5 狀態讀錯：' + label)
    if problems:
        record('FAIL', title, '；'.join(problems))
        return False
    tracked = [p for p in run(['git', 'ls-files', '-z'], cwd=ROOT).stdout.split('\0') if p]

    def read_repo(rel):
        try:
            return (ROOT / rel).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            return None
    residue = residue_findings(tracked, read_repo, names, dirs)
    road = read_repo('docs/roadmap.md')
    strict = phase_exited(road, 5) is True
    kinds = {}
    for f in residue:
        kind = f.split('：', 1)[1].split('「')[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    summary = '、'.join('%s %d 處' % kv for kv in sorted(kinds.items()))
    detail = '舊名 %s（從版本更替表與 RETIRED_NAMES 讀）' % '、'.join(names)
    if residue and strict:
        record('FAIL', title, 'v4 已生效，現行區還有 %s：%s' % (summary, '；'.join(residue[:5])))
        return False
    if residue:
        record('NOTE', title, '期 5 退出前要清完（路線圖期 5 退出條件「D16 掃描無殘留」）：%s，例如 %s；%s；'
               '5 種反例與 7 種放行、期 5 狀態 3 種' % (summary, residue[0], detail))
        return True
    record('OK', title, '現行區沒有舊名的檔名、資料夾、程式字串或 source 標籤；%s；5 種反例與 7 種放行、期 5 狀態 3 種' % detail)
    return True


def step_eol(dest):
    # 封存區不開檔（v3 Q39）；它在 Git 裡的內容由「封存原件」的 blob 比對守。
    tracked = [
        ROOT / p for p in
        run(['git', 'ls-files'], cwd=ROOT).stdout.split('\n')
        if p and not p.startswith(ARCHIVE_DIR)
    ]
    generated = [f for f in dest.rglob('*') if f.is_file() and '.git' not in f.parts]
    bad = [f for f in tracked + generated if f.is_file() and crlf_count(f)]
    # 反例：一個含 CRLF 的檔要被數到，純 LF 的不算（F29：repo 乾淨時這項本來沒有任何東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='eol-probe-'))
    try:
        (probe / 'crlf.txt').write_bytes(b'a\r\nb\r\n')
        (probe / 'lf.txt').write_bytes(b'a\nb\n')
        if crlf_count(probe / 'crlf.txt') != 2 or crlf_count(probe / 'lf.txt'):
            bad.append(probe / '反例沒照預期：CRLF 檔要數到 2、LF 檔要是 0')
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if bad:
        record('FAIL', '行末全 LF', f'{len(bad)} 檔含 CRLF：{[str(b) for b in bad[:5]]}')
        return False
    record('OK', '行末全 LF', f'本 repo {len(tracked)} 檔＋骨架 {len(generated)} 檔；1 個反例、1 個放行樣本')
    return True


# ── 已修正的主張不得在別處復活（F15）──────────────────────────────────────
# 這裡刻意**不是**一張「禁句表」：查核報告 F15 的改善建議明寫「不要只增加特定舊句的禁止
# regex，因為新的措辭會再次繞過」。所以每一項都綁在一個**結構**上——範本給該工具的 skill 入口、
# skill 的字母對應、同一條規則的單一定義——句子怎麼改寫都還是得跟那個結構對得起來。
# 2026-12-07 專用規則 5：標記一律等於 VERSION。日期加序號的兩種算法與「跟版本行不保證同號」都退役了。
CLAIM_MARKER = '標記一律等於 `VERSION`'
RETIRED_MARKER_CLAIMS = ('不保證同號', '當天第幾個帶 `source:` 標記的改動', '範本當天的第幾次修改')
# 否認句要**跟工具名相鄰**才算在講那個工具：`AGENTS.md` 有一行同時提到 Codex 與「沒有全域
# 副本、或工具不會自動載入 skill」，那是在講這個 repo 少一個檔，不是在講 Codex 少一層機制。
# 兩件事同形，只靠「同一行」分不開（加這一項的當下就誤判到）。
CLAIM_DENY = r'%s[^。\n]{0,20}(?:沒有|不支援)[^。\n]{0,16}skill'
CLAIM_QUOTE = re.compile(r'「[^」]*」')
# 各工具的 skill 載入器讀的入口（3.8、3.16）。範本有這個檔，散文就不得說那個工具沒有 skill。
# 2026-12-08 以前綁在能力表「自動載入程序檔」那一格；能力表改成兩欄後沒有這一列，改綁部署的檔。
SKILL_ENTRIES = {'Claude Code': '.claude/skills/handoff/SKILL.md', 'Codex': '.agents/skills/handoff/SKILL.md',
                 'Antigravity': '.agents/skills/handoff/SKILL.md'}


def claim_text(line):
    """把「」裡的內容拿掉之後的那一行：引用不算主張。

    保留理由時常要引用被改掉的舊說法；不區分引用與主張，守門人會逼下一棒把理由刪掉。
    """
    return CLAIM_QUOTE.sub('', line)


def claim_problems(docs, skill_tools):
    """docs：{'kit', 'readme', 'dep_readme', 'dep_skill', 'agents'} → 問題清單。

    skill_tools：範本有 skill 入口的工具名（見 SKILL_ENTRIES）。
    """
    problems = []

    # ① 散文不得否認範本給了 skill 入口的工具有 skill。
    yes = set(skill_tools)
    if not yes:
        problems.append('範本沒有任何工具的 skill 入口，這一項無從判斷')
    else:
        for name in sorted(docs):
            for line in docs[name].split('\n'):
                bare = claim_text(line)
                for tool in sorted(yes):
                    for hit in re.finditer(CLAIM_DENY % re.escape(tool), bare):
                        # 「…沒有 handoff skill」講的是少一個檔，不是少一層機制。例外只能看
                        # 命中的那一段，不能整行放行：要擋的句子跟「handoff skill」常在同一行。
                        if 'handoff skill' in hit.group(0):
                            continue
                        problems.append('%s 有一句說「%s 沒有 skill」，但範本有它的 skill 入口：%s'
                                        % (name, tool, hit.group(0)[:40]))

    # ② 交接 prompt 不得有自己的字母編號（曾經跟 skill 正好相反）。README 範本不放交接 prompt
    #    （v3 Q40）：README 部署後不更新，放在那裡的程序一定會過期。
    if '**A 接棒**' not in docs['kit'] or '**B 交棒**' not in docs['kit']:
        problems.append('範本的 skill 模式表沒有「**A 接棒**／**B 交棒**」，字母對應無從比對')
    sec = docs['dep_readme']
    if '## 換一個 AI 接手工作' in sec or re.search(r'^#+ .*(?:收工時|開工時)', sec, re.M):
        problems.append('README 範本又放了交接 prompt——程序的家是 AGENTS 共用制度與 handoff skill')
    if re.search(r'^#+ *[AB] *[.．、]', sec, re.M):
        problems.append('README 範本又長出自己的 A／B 編號——字母只留 skill 那一套')
    i = sec.find('## 協作方式')
    collab = sec[i:sec.find('\n## ', i + 3)] if i >= 0 else ''
    if '「接棒」' not in collab or '「交棒」' not in collab:
        problems.append('README 範本的「## 協作方式」沒寫出跟 AI 說「接棒」「交棒」')

    # ③ verify_state 不得被「有憑證」這個不相干的前提擋掉。
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            if 'verify_state' in line and re.search(r'有憑證(?:才|就)', claim_text(line)):
                problems.append('%s 把 verify_state 寫成有憑證才跑：%s'
                                % (name, line.strip()[:50]))
    # 交接協定已移出範本（v3 Q41），「一律跑」由 skill 的 A4 帶著。
    if '**一律跑**' not in docs['dep_skill']:
        problems.append('handoff skill 的一鍵驗證沒有寫「一律跑」')

    # ④ 版本標記只有一種定義：一律等於 VERSION（2026-12-07 專用規則 5）。範本說明與 AGENTS 要寫出來；
    #    退役的日期序號算法與「不保證同號」只能出現在引用裡。標記本身是否一致由「共用檔版本標記」查。
    for name in ('kit', 'agents'):
        if CLAIM_MARKER not in docs[name]:
            problems.append('%s 沒有寫「%s」' % (name, CLAIM_MARKER))
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            for claim in RETIRED_MARKER_CLAIMS:
                if claim in claim_text(line):
                    problems.append('%s 還在用退役的標記規則「%s」：%s' % (name, claim, line.strip()[:50]))

    # ⑤ 可攜層不得被寫成「到哪都成立」——載入、遵循、執行是三種不同的證據。
    if '載入、遵循、執行是三種不同的證據' not in docs['kit']:
        problems.append('範本沒有把「載入／遵循／執行是三種證據」寫出來')
    for name in sorted(docs):
        for line in docs[name].split('\n'):
            if '到哪都成立' in claim_text(line):
                problems.append('%s 還在寫「可攜層到哪都成立」：%s' % (name, line.strip()[:50]))
    if '層自動發生' in docs['readme']:
        problems.append('README 還在寫「層自動發生」——那幾層壓低漏做的機會，不保證發生')
    return problems


def step_claims(dest):
    """已修正的主張不得在範本、操作卡與入口文件裡復活（查核報告 F15）。

    每一項都綁在一個結構上（部署的 skill 入口、skill 的字母對應、同一條規則的單一定義），
    不是禁句表，因為新的措辭會繞過禁句。只守可機械判定的那一面；「舊版 …」的引用刻意放行，
    保留理由時常要引用舊說法。
    """
    docs = {
        'kit': kit_text(),
        'readme': read_lf(ROOT / 'README.md'),
        'agents': read_lf(ROOT / 'AGENTS.md'),
        'maintenance': '\n'.join(read_lf(p) for p in recipe_files()),
        'dep_readme': read_lf(dest / 'README.md'),
        'dep_skill': skill_text(dest),
    }
    skill_tools = sorted(tool for tool, rel in SKILL_ENTRIES.items() if (dest / rel).is_file())
    problems = claim_problems(docs, skill_tools)
    if problems:
        record('FAIL', '已修正的主張沒復活', '；'.join(problems[:6]))
        return False

    # 負向測試：五項各自要擋得住一次真的退化。
    cases = (
        ('有 skill 入口卻說沒有 skill', 'dep_readme',
         lambda t: t.replace('## 協作方式', '## 協作方式\n\nCodex 沒有 skill 機制。')),
        ('README 又長出 A／B 編號', 'dep_readme',
         lambda t: t.replace('## 協作方式', '### A. 交棒\n\n## 協作方式')),
        ('README 又放回交接 prompt', 'dep_readme',
         lambda t: t.replace('## 協作方式', '## 換一個 AI 接手工作\n\n## 協作方式')),
        ('README 不講接棒交棒', 'dep_readme',
         lambda t: t.replace('「接棒」', '「開工」')),
        ('verify_state 又變成有憑證才跑', 'dep_skill',
         lambda t: t.replace('**一律跑**，不是「有憑證才跑」', '`verify_state` 有憑證才跑')),
        ('skill 不寫一律跑', 'dep_skill', lambda t: t.replace('**一律跑**', '跑')),
        ('標記規則退回日期序號', 'maintenance',
         lambda t: t + '\n- 標記寫改動當天的日期，序號算當天第幾個帶 `source:` 標記的改動。\n'),
        ('不再寫標記等於 VERSION', 'agents', lambda t: t.replace(CLAIM_MARKER, '標記照改動日期寫')),
        ('可攜層又寫成到哪都成立', 'kit',
         lambda t: t.replace('- **可攜層——不需要任何設定就讀得到**',
                             '- **可攜層——到哪都成立**')),
        # 標題的層數會變，所以錨點只取不含層數的那半句。
        ('README 又寫層自動發生', 'readme',
         lambda t: t.replace('把漏做的機會壓低', '自動發生')),
    )
    missed = []
    for name, key, mutate in cases:
        bad = dict(docs)
        bad[key] = mutate(docs[key])
        if bad[key] == docs[key]:
            missed.append('%s（改寫沒命中，測試本身壞了）' % name)
        elif not claim_problems(bad, skill_tools):
            missed.append(name)
    if missed:
        record('FAIL', '已修正的主張沒復活', '負向測試沒排到：%s' % '、'.join(missed))
        return False

    record('OK', '已修正的主張沒復活',
           '散文不否認有 skill 入口的工具、字母只剩 skill 那一套、verify_state 不以憑證為前提、'
           '版本標記單一定義（等於 VERSION）、可攜層不過度保證；%d 個負向測試通過' % len(cases))
    return True


def step_architecture_summary(dest):
    # CLAUDE.md 那一列要寫出「它只是一行 import」：寫成別的（例如「指向 AGENTS.md」）就會有人
    # 把它當成第二份規則來維護，而 Claude Code 有 CLAUDE.md 就不原生讀 AGENTS.md。
    def problems(docs):
        bad = []
        for name, text in docs.items():
            pointers = [line for line in text.splitlines()
                        if line.startswith('|') and 'CLAUDE.md' in line
                        and ('| 3.2 |' in line or line.startswith('| [CLAUDE.md](CLAUDE.md)')
                             or line.startswith('| `CLAUDE.md`'))]
            if not pointers or any('import' not in line and '@AGENTS.md' not in line
                                   for line in pointers):
                bad.append(name + ' 沒寫 CLAUDE.md 用 import')
        return bad
    docs = {'repo': read_lf(ROOT / 'ARCHITECTURE.md'), 'generated': read_lf(dest / 'ARCHITECTURE.md')}
    bad = problems(docs)
    for name in docs:
        mutant = dict(docs)
        mutant[name] = docs[name].replace('import', '只有標題不同').replace('@AGENTS.md', '指向規則')
        if not problems(mutant):
            bad.append('負向測試未抓到指標摘要退化：' + name)
    record('FAIL' if bad else 'OK', '結構摘要一致性', '；'.join(bad) if bad else
           '本 repo 與生成 ARCHITECTURE 寫明 CLAUDE.md 用 import；兩個負向測試')
