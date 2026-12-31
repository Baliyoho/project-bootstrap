#!/usr/bin/env python3
"""Build bootstrap.py from its source in src/kit/ (P1 slice 3, 2026-11-11; v3 Q49, Q50).

Source layout:
- src/kit/kit.md: the deployment package's prose. Inside a section 3.x fenced
  block, a single line ``<!-- kit-file: <deploy path> -->`` stands for the body.
- src/kit/files/<deploy path>.tmpl: one template file per deployed file. The
  .tmpl suffix keeps a template .gitignore, .gitattributes, skill or hook config
  from taking effect inside this repo.

- src/kit/capabilities.json: the capability matrix (P2 slice 4). A line
  ``<!-- kit-table: <name> -->`` in kit.md stands for that rendered table, so
  the cross-tool tables have one home. Rendering lives in
  src/project_bootstrap/capabilities.py.

One committed build output:

- bootstrap.py: the installer projects run (v3 Q49). It is
  src/project_bootstrap/installer.py, the templates and owners.json embedded,
  and the merge functions of tools/sync_project.py copied verbatim (SHARED), so
  install, update and sync share one implementation.

build() still assembles kit.md and the templates into one text, the way the
deployment package PROJECT-BOOTSTRAP.md used to be committed. Since v3 Q50 that
text is not a file any more: verify_bootstrap.py and sync_project.py build it in
memory with kit_text(). The Git history of PROJECT-BOOTSTRAP.md stays readable
for sync_project.py's list of published versions.

Edit the source and rerun:

    python3 -X utf8 tools/build_kit.py            # stamp version markers, write bootstrap.py
    python3 -X utf8 tools/build_kit.py --check    # exit 1 if a marker or bootstrap.py is out of date

Every template's ``source: src/kit v<version>`` marker equals VERSION
(AGENTS.md rule 5 since 2026-12-07): the write run rewrites them from VERSION, nobody types them.

Standard library only (Python 3.12+), like verify_bootstrap.py.
"""
import argparse
import ast
import json
import pathlib
import re
import runpy
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))
from project_bootstrap import capabilities  # noqa: E402

SOURCE = ROOT / 'src' / 'kit'
PROSE = SOURCE / 'kit.md'
FILES = SOURCE / 'files'
# Retired output (v3 Q50). Kept as a name so a stray copy can be refused.
RETIRED = ROOT / 'PROJECT-BOOTSTRAP.md'
INSTALLER = ROOT / 'src' / 'project_bootstrap' / 'installer.py'
SYNC = ROOT / 'tools' / 'sync_project.py'
BOOTSTRAP = ROOT / 'bootstrap.py'
# Names bootstrap.py takes verbatim from sync_project.py, in that file's order.
# sync() and apply_plan() are the update mode; the rest is what they call.
SHARED = (
    'read', 'write', 'by_update', 'INSERTS', 'report_update', 'document_lines', 'repair_headings',
    'repair_roadmap_columns',
    'SKILL_DIR', 'SKILL_ENTRY', 'LEGACY_SKILL_DIR', 'LEGACY_SKILL', 'LEGACY_HOOKS', 'HANDOFF_PROGRAM', 'SELF_CHECK', 'SKILL_PARTS', 'WHOLE', 'SURGICAL', 'SETTINGS_START', 'SETTINGS_END',
    'WIRING', 'TURN_SCRIPT', 'TURN_FILES', 'BASE_SCRIPTS', 'OWNED_SCRIPTS', 'CODEX_WIRING', 'CODEX_LAUNCHER', 'CODEX_RULES', 'AG_WIRING', 'AG_WRAPPER', 'PARTIAL', 'INSTANCE',
    'BUSY_FIELD', 'HANDOFF_RENAMES', 'VERIFY_FIELD', 'DEFAULT_VERIFY', 'OUTSIDE_SECTION', 'MOVES', 'REGIONS', 'SHARED_REGION', 'SHARED_START', 'SHARED_END',
    'LEGACY_HANDOFF_HEADINGS', 'LEGACY_RULES_HEADING',
    'split_settings', 'merge_check_system', 'known_hook_commands', 'handler_scripts', 'scripts_in',
    'merge_group', 'merge_wiring', 'ensure_busy_field', 'ensure_handoff_v4', 'ensure_progress_heading',
    'region_marks', 'region_span', 'merge_region', 'shared_block', 'merge_shared_section',
    'legacy_rule_sections', 'legacy_handoff_sections', 'Plan', 'apply_plan',
    'project_read', 'owned_digest', 'sync_moves', 'sync_wiring', 'merge_all_regions', 'sync_region_file',
    'sync_shared_section', 'sync_regions', 'sync',
)
SUFFIX = '.tmpl'
DIRECTIVE_RE = re.compile(r'^<!-- kit-file: (\S+) -->$')
HEAD_RE = re.compile(r'^### 3\.\d+ ')
FENCE_RE = re.compile(r'^(`{3,})(\w*)\s*$')


class KitError(Exception):
    pass


# 開場 hook 依標記辨識本機版本，也相容舊專案的 PROJECT-BOOTSTRAP.md 標記。
VERSION_FILE = ROOT / 'VERSION'
MARKER = re.compile(r'(source: src/kit v)([0-9][0-9.-]*[0-9])')


def needs_marker(rel, entry):
    """制度擁有、整份或分區更新的檔要帶標記；JSON 接線塞不進註解，有產生區段的檔由區段的開始標記帶。
    `"marker": "none"` 是明說的豁免：`CLAUDE.md` 規定恰好一行 `@AGENTS.md`，放不下標記。"""
    if entry.get('marker') == 'none':
        return False
    return bool(entry.get('regions')) or (entry.get('owner') in ('core', 'adapter')
                                          and entry.get('update') != 'wiring')


def marker_problems(files, owners, version):
    """回報缺標記、或標記跟 VERSION 不同的範本。"""
    bad = []
    for rel in sorted(files):
        found = [m.group(2) for m in MARKER.finditer(files[rel])]
        if not found and needs_marker(rel, owners.get(rel, {})):
            bad.append('%s 沒有 source 版本標記' % rel)
        bad.extend('%s 的版本標記 v%s 與 VERSION %s 不同' % (rel, v, version) for v in found if v != version)
    return bad


def stamp(text, version):
    return MARKER.sub(lambda m: m.group(1) + version, text)


def stamp_sources(version, folder=FILES):
    """把 src/kit/files 每個範本的標記改成 VERSION；回傳改過的範本。"""
    changed = []
    for path in sorted(folder.rglob('*' + SUFFIX)):
        with open(path, encoding='utf-8', newline='') as handle:
            text = handle.read()
        new = stamp(text, version)
        if new != text:
            with open(path, 'w', encoding='utf-8', newline='') as handle:
                handle.write(new)
            changed.append(path.relative_to(folder).as_posix())
    return changed


# ── 文件指南與共用結構段：由 kit.md 第 2 節產生 ──────────────────────────
# 結構表與文件規定的家只有一個：kit.md 第 2 節。部署文件讀不到 kit.md，所以範本帶產生的副本：
# docs/doc-guide.md 的「共用文件規定」區段是第 2 節全文，ARCHITECTURE.md 的「共用結構」區段是
# 從文件表與機制表抽出的短表（--check 會報不一致）。抽的時候照通則 2 去掉部署專案讀不到的東西：
# 第 2 節自己的開場（提到本 repo 的路線圖）、需求與決策編號、範本說明的章節號。
STRUCTURE_SECTION = '## 2. 檔案結構與文件規定'
STRUCTURE_MARK = '<!-- kit-structure -->'
STRUCTURE_FILE = 'ARCHITECTURE.md'
STRUCTURE_REGION = ('<!-- 共用結構開始', '<!-- 共用結構結束 -->')
GUIDE_FILE = 'docs/doc-guide.md'
GUIDE_REGION = ('<!-- 共用文件規定開始', '<!-- 共用文件規定結束 -->')
GUIDE_HEAD = ('> **本檔回答**：新內容該寫進哪份文件；每份文件放什麼、不放什麼、怎麼寫、誰能寫。'
              '東西在哪看 [`ARCHITECTURE.md`](../ARCHITECTURE.md)。本區段是範本的文件設計原則、結構表與文件規定；'
              '專案自己新增的文件寫在下方「專案文件」。\n\n'
              '**快速查找**　[文件設計原則](#文件設計原則) · [內容放哪](#內容放哪) · [文件一覽](#文件) · [機制](#機制) · '
              '[常態入口預算](#常態入口預算) · [專案文件](#專案文件)\n\n'
              '**各檔寫法**　[規則](#agentsmd) · [交接](#handoffmd) · [使用說明](#readmemd) · '
              '[結構](#architecturemd) · [路線圖](#docsroadmapmd) · [理由](#docsrationalemd) · '
              '[歷史](#docshistorymd) · [決策](#docsdecisionsmd) · [名詞](#docsglossarymd)')
SHORT_HEAD = ('每個專案都有的共用文件與機制。每份放什麼、不放什麼、怎麼寫、誰能寫，見 '
              '[`docs/doc-guide.md`](docs/doc-guide.md)。必備＝每個部署專案都有；條件式＝條件成立才建；'
              '選用＝專案自己決定。')
SHORT_TABLES = ('### 文件', '### 機制')
# 編號只出現在括號裡的，整段或那幾個 token 去掉；散在句子裡的少數幾句逐句改寫，每句都要
# 命中剛好一次——kit.md 第 2 節改到這些句子時，build_kit 會失敗而不是默默發出帶編號的副本。
IDS = re.compile(r'(?:如\s*)?(?:(?:需求|決策書|查核報告)?\s*v?\d*\s*[FDIQR]\d+[ab]?|設計原則\s*\d+)(?:\s*[、，,；;]\s*)?')
PAREN_IDS = re.compile(r'[（(]\s*[）)]')
SECTION_REF = re.compile(r'[（(]?如?「?見\s*3\.\d+」?[）)]?')
STRUCTURE_REWRITES = (
    ('；找不找得到照 F53 的怎麼驗，從指定入口循指引核對。', '。'),
    ('- **判定與結束碼照 D2**：', '- **判定與結束碼**：'),
    ('只靠遵守：內容是否當下狀態；有沒有混進歷史由 F53 的 handoff-ab 情境驗。',
     '只靠遵守：內容是否當下狀態，有沒有混進歷史。'),
    # 設計原則併入文件指南共用區段：ARCHITECTURE 短表不提，doc-guide 裡改稱「文件設計原則」
    ('（如設計原則併入 `docs/doc-guide.md` 共用區段）', '（如文件設計原則已併入 `docs/doc-guide.md` 共用區段）'),
    ('設計原則 0 的「理解它所需的知識都有索引可循」不另開一份檔', '「理解文件所需的知識都有索引可循」不另開一份檔'),
    ('；設計原則的連結除外（通則 2）', '（通則 2）'),
    # 部署專案讀不到範本自己的檔：擁有者的分類照樣寫，檔名拿掉
    ('- **擁有者**照 `owners.json`：core', '- **擁有者**分三種：core'),
    ('- **`owners.json`**：留在範本裡、由安裝程式內嵌，不部署到專案。\n', ''),
)
PRINCIPLES_FILE = 'docs/design/principles.md'


def principles_section():
    """從 docs/design/principles.md 抽出原則 0–11 正文，嵌入 docs/doc-guide.md 共用區段。"""
    lines = read_lf(ROOT / PRINCIPLES_FILE).split('\n')
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith('0. '))
    except StopIteration:
        raise KitError('%s 找不到「0. 」開頭的原則條文' % PRINCIPLES_FILE)
    body = '\n'.join(lines[start:]).strip()
    return '### 文件設計原則\n\n' + body


def structure_body(prose):
    """kit.md 第 2 節的行（不含節標題）。"""
    lines = prose.split('\n')
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith(STRUCTURE_SECTION))
    except StopIteration:
        raise KitError('kit.md 找不到「%s」' % STRUCTURE_SECTION)
    end, fenced = len(lines), False
    for i in range(start + 1, len(lines)):
        if lines[i].startswith('```'):
            fenced = not fenced          # 條件式文件的最小骨架裡也有「## 」，不是下一節
        elif not fenced and lines[i].startswith('## '):
            end = i
            break
    return lines[start + 1:end]


def structure_copy(prose):
    """kit.md 第 2 節，去掉部署專案讀不到的引用。"""
    body = structure_body(prose)
    while body and (not body[0].strip() or not body[0].startswith(('-', '#', '|'))):
        body.pop(0)          # 第 2 節的開場段只對本 repo 有意義（提到路線圖 I7、I11 的進度）
    while body and (not body[-1].strip() or body[-1].strip() == '---'):
        body.pop()
    text = '\n'.join(body)
    for before, after in STRUCTURE_REWRITES:
        if text.count(before) != 1:
            raise KitError('共用結構段的改寫規則在 kit.md 第 2 節命中 %d 次，不是 1 次：%s'
                           % (text.count(before), before[:24]))
        text = text.replace(before, after)
    return deployable(text)


def deployable(text):
    """去掉需求與決策編號、範本章節號；還留著部署專案讀不到的字就失敗。"""
    text = SECTION_REF.sub('', text)
    # 括號裡只有編號的整組去掉，其餘括號只去掉編號 token
    text = re.sub(r'[（(]([^（）()]*)[）)]',
                  lambda m: '（%s）' % IDS.sub('', m.group(1)) if IDS.search(m.group(1)) else m.group(0),
                  text)
    text = PAREN_IDS.sub('', text).replace('  ', ' ')
    text = re.sub(r'[、，,；;]\s*(?=[）)])', '', text)   # 去掉編號後剩下的連接符號
    text = '\n'.join(line.rstrip() for line in text.split('\n'))
    left = (re.findall(r'[FDIQR]\d+[ab]?', text) + re.findall(r'owners\.json', text)
            + re.findall(r'(?<!文件)設計原則', text))
    if left:
        raise KitError('共用結構段還留著部署專案讀不到的編號 %s：在 kit.md 第 2 節改寫那一句，'
                       '或把它加進 build_kit 的 STRUCTURE_REWRITES' % '、'.join(sorted(set(left))))
    return text


def short_desc(text):
    """長表的用途欄搬到短表後指不到東西的字：「見下」改成指向文件指南，通則編號拿掉（通則只在文件指南）。"""
    text = re.sub(r'(範圍|分段)見下', r'\1見 `docs/doc-guide.md`', text)
    return re.sub(r'（通則 \d+）', '', text)


def short_table(prose):
    """ARCHITECTURE.md 的共用結構段：文件表與機制表各取路徑、用途、必備或條件式三欄。"""
    body = structure_body(prose)
    out = [SHORT_HEAD]
    for heading in SHORT_TABLES:
        try:
            i = body.index(heading)
        except ValueError:
            raise KitError('kit.md 第 2 節找不到「%s」' % heading)
        rows = []
        for line in body[i + 1:]:
            if line.startswith('#'):
                break
            if line.startswith('|') and not line.startswith('|---'):
                rows.append([c.strip() for c in line.strip().strip('|').split('|')])
            elif rows and not line.strip():
                break
        if len(rows) < 2:
            raise KitError('kit.md 第 2 節「%s」沒有表格' % heading)
        out += ['', heading, '', '| 路徑 | 回答什麼 | 必備／條件式 |', '|---|---|---|']
        for r in rows[1:]:
            out.append('| %s | %s | %s |' % (r[0], short_desc(r[1]), r[2]))
    return deployable('\n'.join(out))


def stamp_region(files, rel, region, content):
    """把 content 寫進範本 rel 的 region 標記之間；回傳新的範本內容（沒變就回原文）。"""
    text = files.get(rel)
    if text is None:
        raise KitError('少了 %s 範本' % rel)
    begin, close = region
    if text.count(begin) != 1 or text.count(close) != 1:
        raise KitError('%s 範本的「%s」標記不是剛好一對' % (rel, begin[5:]))
    head, rest = text.split(begin, 1)
    marker, body = rest.split('-->', 1)
    return head + begin + marker + '-->\n' + content + '\n' + close + body.split(close, 1)[1]


def stamp_structure(files, prose):
    """ARCHITECTURE.md 範本的共用結構段（短表）。"""
    return stamp_region(files, STRUCTURE_FILE, STRUCTURE_REGION, short_table(prose))


def stamp_repo_guide(prose, text=None):
    """本 repo 自己的 docs/doc-guide.md：共用文件規定跟部署出去的那份相同（本 repo 照部署結構），
    標記一起寫成 VERSION（AGENTS.md 專用規則 5）。"""
    guide = stamp(read_lf(ROOT / GUIDE_FILE) if text is None else text, read_lf(VERSION_FILE).strip())
    return stamp_region({GUIDE_FILE: guide}, GUIDE_FILE, GUIDE_REGION,
                        GUIDE_HEAD + '\n\n' + principles_section() + '\n\n' + structure_copy(prose))


def stamp_guide(files, prose):
    """docs/doc-guide.md 範本的共用文件規定（文件設計原則＋第 2 節全文）。"""
    return stamp_region(files, GUIDE_FILE, GUIDE_REGION,
                        GUIDE_HEAD + '\n\n' + principles_section() + '\n\n' + structure_copy(prose))


# ── Codex／Antigravity 指標檔的 description：從權威版的 frontmatter 取（通則 1）──
POINTER = '.agents/skills/handoff/SKILL.md'
AUTHORITY = '.bootstrap/handoff/SKILL.md'
# 權威內容在工具中立的 .bootstrap/（Q117、Q138）；Claude Code 只從 .claude/skills/ 找 skill，所以那裡也是指標。
POINTER_PAIRS = (
    (AUTHORITY, '.claude/skills/handoff/SKILL.md'),
    (AUTHORITY, '.agents/skills/handoff/SKILL.md'),
    ('.bootstrap/self-check/SKILL.md', '.claude/skills/self-check/SKILL.md'),
    ('.bootstrap/self-check/SKILL.md', '.agents/skills/self-check/SKILL.md'),
)
DESCRIPTION = re.compile(r'^description: (.*)$', re.M)


def pointer_description(files, authority=AUTHORITY, pointer=POINTER):
    """指標檔該有的 description 行。"""
    for rel in (authority, pointer):
        if rel not in files:
            raise KitError('少了 %s 範本' % rel)
    match = DESCRIPTION.search(files[authority])
    if not match:
        raise KitError('%s 的 frontmatter 沒有 description' % authority)
    # 指標與權威版的 description 必須逐字相同。
    return 'description: ' + match.group(1)


GLOSSARY = 'docs/glossary.md'
DEPLOY_TAG = ' <!-- deploy -->'


def stamp_glossary(files, source):
    """只取共用名詞中的部署條目，保留範本檔頭與專案填寫區。"""
    shared = source.split('## 專案名詞', 1)[0].partition('## 共用名詞\n')[2]
    rows = [line.removesuffix(DEPLOY_TAG) for line in shared.splitlines() if line.endswith(DEPLOY_TAG)]
    if not rows or any(not row.startswith('- **') for row in rows):
        raise KitError('共用名詞缺少部署條目或格式錯誤')
    text = files[GLOSSARY]
    start = re.search(r'^<!-- 共用名詞開始 .* -->\n', text, re.M)
    end = '<!-- 共用名詞結束 -->'
    if not start or text.count(end) != 1 or text.index(end) < start.end():
        raise KitError('名詞表範本缺少成對的共用名詞標記')
    return text[:start.end()] + '\n'.join(rows) + '\n' + text[text.index(end):]


def untagged_terms(files, source):
    """共用名詞裡沒標部署、部署檔（名詞表以外）卻用到的名詞：部署專案查不到它的意思。"""
    shared = source.split('## 專案名詞', 1)[0].partition('## 共用名詞\n')[2]
    used = '\n'.join(text for rel, text in sorted(files.items()) if rel != GLOSSARY)
    return [name for line in shared.splitlines() if line.startswith('- **') and not line.endswith(DEPLOY_TAG)
            for bold in re.findall(r'\*\*(.+?)\*\*', line.split('：', 1)[0])
            for name in bold.split('／') if name in used]


def stamp_pointer(files, authority=AUTHORITY, pointer=POINTER):
    """把指標檔的 description 換成權威版的；回傳新的範本內容（沒變就回原文）。"""
    text = files[pointer]
    match = DESCRIPTION.search(text)
    if not match:
        raise KitError('%s 的 frontmatter 沒有 description' % pointer)
    return text[:match.start()] + pointer_description(files, authority, pointer) + text[match.end():]


def read_lf(path):
    with open(path, encoding='utf-8', newline='') as handle:
        return handle.read().replace('\r\n', '\n')


def write_lf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as handle:
        handle.write(text)


def section_blocks(lines):
    """Yield (paths, [(open, close) line indexes]) per section 3.x, the way extract() reads it."""
    heads = [i for i, line in enumerate(lines) if HEAD_RE.match(line)]
    for n, i in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        paths = [p for p in re.findall(r'`([^`]+)`', lines[i]) if '.' in p or '/' in p]
        blocks, j = [], i
        while j < end:
            match = FENCE_RE.match(lines[j])
            if not match:
                j += 1
                continue
            k = j + 1
            while k < end and lines[k].rstrip() != match.group(1):
                k += 1
            blocks.append((j, k))
            j = k + 1
        yield paths, blocks


def split(kit):
    """Turn a built PROJECT-BOOTSTRAP.md into (prose, {deploy path: content})."""
    lines = kit.split('\n')
    files, replace = {}, {}
    for paths, blocks in section_blocks(lines):
        if not paths or not blocks:
            continue
        if len(blocks) < len(paths):
            raise KitError('section has fewer blocks than files: %s' % ', '.join(paths))
        for path, (start, end) in zip(paths, blocks):
            if path in files:
                raise KitError('file appears twice: ' + path)
            files[path] = '\n'.join(lines[start + 1:end]) + '\n'
            replace[start] = (end, path)
    out, i = [], 0
    while i < len(lines):
        out.append(lines[i])
        if i in replace:
            end, path = replace[i]
            out.append('<!-- kit-file: %s -->' % path)
            out.append(lines[end])
            i = end
        i += 1
    return '\n'.join(out), files


def build(prose, files):
    """Inverse of split: put every template back into its fenced block."""
    lines = prose.split('\n')
    out, used, fence = [], [], None
    for line in lines:
        if capabilities.TABLE_RE.match(line):
            raise KitError('kit-table not expanded (load_source renders it): ' + line)
        match = FENCE_RE.match(line)
        directive = DIRECTIVE_RE.match(line)
        if directive:
            path = directive.group(1)
            if fence is None:
                raise KitError('kit-file outside a fenced block: ' + path)
            if path in used:
                raise KitError('kit-file used twice: ' + path)
            if path not in files:
                raise KitError('kit-file has no template: ' + path)
            body = files[path]
            if not body.endswith('\n'):
                raise KitError('template must end with a newline: ' + path)
            if any(row.rstrip() == fence for row in body[:-1].split('\n')):
                raise KitError('template contains its own closing fence: ' + path)
            used.append(path)
            out.append(body[:-1])
            continue
        if match and fence is None:
            fence = match.group(1)
        elif fence is not None and line.rstrip() == fence:
            fence = None
        out.append(line)
    unused = sorted(set(files) - set(used))
    if unused:
        raise KitError('templates not used by kit.md: ' + ', '.join(unused))
    return '\n'.join(out)


def expand_tables(prose, matrix_text):
    """Render every kit-table line from capabilities.json text."""
    try:
        return capabilities.render_tables(prose, capabilities.load(matrix_text))
    except capabilities.MatrixError as exc:
        raise KitError('capabilities.json: %s' % exc)


def load_source(source=SOURCE):
    prose, files = load_raw(source)
    return expand_tables(prose, read_lf(source / 'capabilities.json')), files


def load_raw(source=SOURCE):
    """kit.md with its kit-table lines still in place, and the templates."""
    files = {}
    root = source / 'files'
    for path in sorted(root.rglob('*')):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            if not rel.endswith(SUFFIX):
                raise KitError('template without %s suffix: %s' % (SUFFIX, rel))
            files[rel[:-len(SUFFIX)]] = read_lf(path)
    return read_lf(source / 'kit.md'), files


def write_source(prose, files, source=SOURCE):
    write_lf(source / 'kit.md', prose)
    for rel, text in files.items():
        write_lf(source / 'files' / (rel + SUFFIX), text)


def node_names(node):
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, ast.Assign):
        return {t.id for t in node.targets if isinstance(t, ast.Name)}
    return set()


def shared_source(sync_text):
    """The SHARED definitions of sync_project.py, verbatim and in file order."""
    tree = ast.parse(sync_text)
    chunks, found = [], set()
    for node in tree.body:
        names = node_names(node) & set(SHARED)
        if names:
            found |= names
            chunks.append(ast.get_source_segment(sync_text, node))
    missing = [n for n in SHARED if n not in found]
    if missing:
        raise KitError('sync_project.py has no ' + ', '.join(missing))
    return '\n\n\n'.join(chunks)


def installer_body(text):
    """installer.py without its module docstring (bootstrap.py has its own)."""
    tree = ast.parse(text)
    first = tree.body[0]
    if not (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)):
        raise KitError('installer.py must start with a docstring')
    return '\n'.join(text.split('\n')[first.end_lineno:]).lstrip('\n')


def build_bootstrap(files, installer_text, sync_text, owners):
    """bootstrap.py: one stdlib-only file with every template embedded."""
    version_match = re.search(r'共用制度開始 source: src/kit v([0-9][0-9.-]*)',
                              files.get('AGENTS.md', ''))
    if not version_match:
        raise KitError('AGENTS.md template has no shared-section version marker')
    version = version_match.group(1)
    retired = json.loads(read_lf(SOURCE / 'retired.json'))
    retired = {'moves': retired['moves'], 'replace': retired.get('replace', {})}
    out = ['#!/usr/bin/env python3',
           '# -*- coding: utf-8 -*-',
           '"""AI 協作專案管理骨架的安裝程式（v%s）。' % version,
           '',
           '用法：',
           '  python3 bootstrap.py --target <專案資料夾>            # 安裝：程式會問訪談題目',
           '  python3 bootstrap.py --target <專案資料夾> --answers answers.json --non-interactive',
           '  python3 bootstrap.py update --target <專案資料夾>     # 更新預演；加 --write 才寫入',
           '',
           '只用 Python 標準函式庫，需要 Python 3.12 以上；只寫本機檔案，不碰網路、不推送。',
           '已存在的同名檔一律不覆寫，新內容寫到旁邊的 <路徑>.bootstrap-new。',
           '"""',
           '# 產物，不要手改：由 project-bootstrap 的 tools/build_kit.py 從 src/kit/、',
           '# src/project_bootstrap/installer.py 與 tools/sync_project.py 產生（需求決策書 v3 Q49）。',
           'import copy',
           installer_body(installer_text).rstrip('\n'),
           '',
           '',
           '# ── 內嵌的範本 ─────────────────────────────────────────────',
           'OWNERS = %s' % json.dumps(owners, ensure_ascii=False, indent=1, sort_keys=True),
           'UPDATES = {rel: entry[\'update\'] for rel, entry in OWNERS.items()}',
           # 搬走的共用檔與可直接換新的無標記檔（src/kit/retired.json，Q138）；sync_project.py 用 load_retired() 讀同一份。
           'RETIRED_DATA = %s' % json.dumps(retired, ensure_ascii=False, sort_keys=True),
           'RETIRED = tuple((m[\'from\'], m[\'to\'], frozenset(m[\'digests\'])) for m in RETIRED_DATA[\'moves\'])',
           'REPLACEABLE = {rel: frozenset(v) for rel, v in RETIRED_DATA[\'replace\'].items()}',
           'TEMPLATES = {}']
    for rel in sorted(files):
        out.append('TEMPLATES[%r] = %r' % (rel, files[rel]))
    out += ['KIT = {\'version\': %r, \'owners\': OWNERS, \'templates\': TEMPLATES}' % version,
            '',
            '',
            '# ── 以下原樣取自 tools/sync_project.py（update 模式與 sync_project.py 共用同一套合併邏輯）──',
            shared_source(sync_text),
            '',
            '',
            "if __name__ == '__main__':",
            '    sys.exit(main(sys.argv[1:], KIT, sys.modules[__name__]))',
            '']
    return '\n'.join(out)


def kit_text():
    """The deployment package text, built in memory from src/kit (v3 Q50)."""
    return build(*load_source())


def stamp_managed(files, owners):
    """使用部署檢查器相同的分段與 JSON 正規化函式，產出可離線比對的摘要。"""
    rel = 'tools/check_system.py'
    checker = runpy.run_path(str(FILES / (rel + SUFFIX)))
    digest = checker['fingerprint']
    managed = {}
    for path, entry in owners.items():
        text = files[path]
        kind = entry['update']
        if kind == 'whole':
            managed[path] = {'whole': digest(text)}
        elif kind == 'regions':
            names = (r['name'] for r in entry['regions'])
            managed[path] = {'regions': {n: digest(checker['region_text'](text, n)) for n in names}}
        elif kind == 'wiring':
            keys = entry['keys']
            managed[path] = {'keys': keys, 'parts': checker['wiring_parts'](text, keys)}
    data = json.dumps(managed, sort_keys=True, ensure_ascii=False, indent=2)
    result, count = re.subn(r'^MANAGED = \{(?:\n.*?^)?\}$', lambda _: 'MANAGED = ' + data,
                            files[rel], flags=re.M | re.S)
    if count != 1:
        raise KitError('找不到唯一的共用內容摘要區段')
    return result


def load_bootstrap(files):
    owners = json.loads(read_lf(SOURCE / 'owners.json'))['files']
    return build_bootstrap(files, read_lf(INSTALLER), read_lf(SYNC), owners)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--check', action='store_true', help='exit 1 if either output is out of date')
    args = parser.parse_args(argv)
    try:
        version = read_lf(VERSION_FILE).strip()
        raw_prose, raw_files = load_raw()
        structure = stamp_structure(raw_files, raw_prose)
        structure_path = FILES / (STRUCTURE_FILE + SUFFIX)
        if structure != raw_files[STRUCTURE_FILE]:
            if args.check:
                print('build_kit: %s 的共用結構段與 kit.md 第 2 節不一致；'
                      '跑 python3 -X utf8 tools/build_kit.py 寫入' % STRUCTURE_FILE)
            else:
                write_lf(structure_path, structure)
                print('build_kit: 已照 kit.md 第 2 節重生 %s 的共用結構段' % STRUCTURE_FILE)
        guide = stamp_guide(raw_files, raw_prose)
        if guide != raw_files[GUIDE_FILE]:
            if args.check:
                print('build_kit: %s 的共用文件規定與 kit.md 第 2 節不一致；'
                      '跑 python3 -X utf8 tools/build_kit.py 寫入' % GUIDE_FILE)
            else:
                write_lf(FILES / (GUIDE_FILE + SUFFIX), guide)
                print('build_kit: 已照 kit.md 第 2 節重生 %s 的共用文件規定' % GUIDE_FILE)
        repo_guide = stamp_repo_guide(raw_prose)
        if repo_guide != read_lf(ROOT / GUIDE_FILE):
            if args.check:
                print('build_kit: 本 repo 的 %s 共用文件規定與 kit.md 第 2 節不一致' % GUIDE_FILE)
            else:
                write_lf(ROOT / GUIDE_FILE, repo_guide)
                print('build_kit: 已照 kit.md 第 2 節重生本 repo 的 %s' % GUIDE_FILE)
        glossary = stamp_glossary(raw_files, read_lf(ROOT / GLOSSARY))
        if glossary != raw_files[GLOSSARY]:
            if args.check:
                print('build_kit: 部署共用名詞與 docs/glossary.md 不一致')
            else:
                write_lf(FILES / (GLOSSARY + SUFFIX), glossary)
                print('build_kit: 已照 docs/glossary.md 重生部署共用名詞')
        pointers_changed = []
        for auth, ptr in POINTER_PAIRS:
            updated = stamp_pointer(raw_files, auth, ptr)
            if updated != raw_files[ptr]:
                pointers_changed.append(ptr)
                if args.check:
                    print('build_kit: %s 的 description 跟權威版不同；'
                          '跑 python3 -X utf8 tools/build_kit.py 寫入' % ptr)
                else:
                    write_lf(FILES / (ptr + SUFFIX), updated)
                    print('build_kit: 已照權威版重生 %s 的 description' % ptr)
        structure_stale = sum(1 for changed in (structure != raw_files[STRUCTURE_FILE],
                                                guide != raw_files[GUIDE_FILE],
                                                repo_guide != read_lf(ROOT / GUIDE_FILE),
                                                bool(pointers_changed),
                                                glossary != raw_files[GLOSSARY])
                              if args.check and changed)
        if not args.check:
            for rel in stamp_sources(version):
                print('build_kit: 版本標記改成 v%s：%s' % (version, rel))
        prose, files = load_source()
        build(prose, files)  # the package text must still assemble
        owners = json.loads(read_lf(SOURCE / 'owners.json'))['files']
        markers = marker_problems(files, owners, version)
        checker = 'tools/check_system.py'
        summary = stamp_managed(files, owners)
        if summary != files[checker]:
            if args.check:
                structure_stale += 1
                print('build_kit: 共用內容摘要與來源不一致')
            else:
                write_lf(FILES / (checker + SUFFIX), summary)
                print('build_kit: 已重生共用內容摘要')
            files[checker] = summary
        outputs = ((BOOTSTRAP, load_bootstrap(files)),)
    except (KitError, OSError, SyntaxError) as exc:
        print('build_kit: ' + str(exc))
        return 2
    for problem in markers:
        print('build_kit: ' + problem + ('；跑 python3 -X utf8 tools/build_kit.py 寫入' if args.check else ''))
    if markers and not args.check:
        return 2  # 寫入後還有問題只剩缺標記，要人補
    stale = (1 if markers else 0) + structure_stale
    for path, built in outputs:
        current = read_lf(path) if path.exists() else None
        if args.check:
            if built != current:
                stale += 1
                print('build_kit: %s 與來源不一致；改來源後跑 python3 -X utf8 tools/build_kit.py' % path.name)
            else:
                print('build_kit: %s 與來源一致' % path.name)
        elif built != current:
            write_lf(path, built)
            if path.suffix == '.py' and hasattr(path, 'chmod'):
                path.chmod(0o755)
            print('build_kit: 已重生 ' + path.name)
        else:
            print('build_kit: %s 已是最新' % path.name)
    if RETIRED.exists():
        print('build_kit: PROJECT-BOOTSTRAP.md 已退休（v3 Q50），不要放回來；說明在 src/kit/kit.md')
        return 1
    return 1 if stale else 0


if __name__ == '__main__':
    sys.exit(main())
