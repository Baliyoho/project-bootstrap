"""F45: the same fact stated differently across documents.

Covers what the acceptance names and no more: a rule written in reverse
(including README, AGENTS and the operation card), two sections of one file
or two files disagreeing, a pending question missing from the registry, and a
settled question still described as pending. Each rule is a declared table of
regular expressions per variant; free prose outside those tables is not judged,
so "未發現" never means the documents agree. A listed document that cannot be
read, or a required rule that matches nowhere in it, is 未知, not a pass.

Lines inside code fences and sections the caller marks as history are skipped,
and every skip is reported so an exclusion cannot hide a finding silently.
"""
from pathlib import Path
import re
import sys

PENDING_WORDS = re.compile(r'待決|待使用者決定|待你決定|等使用者決定')
_HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
_FENCE = re.compile(r'^\s*(```|~~~)')


def sections(text, transparent=False):
    """(heading path, line number, line) per line; fenced lines are counted and
    dropped unless ``transparent`` (a document whose templates live in fences)."""
    path, rows, fenced, skipped = [], [], False, 0
    for number, line in enumerate(text.splitlines(), 1):
        if _FENCE.match(line):
            fenced = not fenced
            continue
        if fenced and not transparent:
            skipped += 1
            continue
        heading = _HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            path = path[:level - 1] + [''] * max(0, level - 1 - len(path)) + [heading.group(2)]
            continue
        rows.append((' > '.join(p for p in path if p), number, line))
    return rows, skipped


def _history(doc, heading, line, history):
    """A history entry names a doc and a ``heading`` or ``line`` pattern (dated log lines)."""
    return any(item['doc'] == doc and (re.search(item['heading'], heading) if 'heading' in item
                                       else re.search(item['line'], line))
               for item in history)


def _scan(docs, history, transparent=()):
    """Readable lines per document, plus skip and unreadable reports."""
    lines, skipped, unknown = {}, [], []
    for doc, text in docs.items():
        if text is None:
            unknown.append((doc, 'doc-unreadable'))
            continue
        rows, fenced = sections(text, doc in transparent)
        kept, excluded = [], 0
        for row in rows:
            if _history(doc, row[0], row[2], history):
                excluded += 1
            else:
                kept.append(row)
        if fenced:
            skipped.append((doc, 'code-fence', fenced))
        if excluded:
            skipped.append((doc, 'history-section', excluded))
        lines[doc] = kept
    return lines, skipped, unknown


def check_rules(lines, rules):
    findings, unknown = [], []
    for rule in rules:
        hits = []
        for doc, rows in lines.items():
            if rule.get('docs') and doc not in rule['docs']:
                continue
            for heading, number, line in rows:
                for variant, patterns in rule['variants'].items():
                    if any(re.search(p, line) for p in patterns):
                        hits.append({'doc': doc, 'section': heading, 'line': number,
                                     'variant': variant})
        for hit in hits:
            if hit['variant'] != rule['canonical']:
                findings.append(dict(hit, rule=rule['id'], code='reverse-rule'))
        variants = {}
        for hit in hits:
            variants.setdefault(hit['variant'], []).append(hit)
        if len(variants) > 1:
            docs = {hit['doc'] for hit in hits}
            for doc in sorted(docs):
                in_doc = {hit['variant'] for hit in hits if hit['doc'] == doc}
                if len(in_doc) > 1:
                    findings.append({'rule': rule['id'], 'doc': doc, 'code': 'section-conflict',
                                     'variants': sorted(in_doc)})
            if len(docs) > 1:
                findings.append({'rule': rule['id'], 'code': 'cross-doc-conflict',
                                 'variants': sorted(variants),
                                 'docs': sorted(docs)})
        for doc in rule.get('required_in', ()):
            if doc not in lines:
                unknown.append((doc, 'required-doc-unreadable:' + rule['id']))
            elif not any(hit['doc'] == doc for hit in hits):
                unknown.append((doc, 'rule-absent:' + rule['id']))
    return findings, unknown


_ENTRY = re.compile(r'^\s*[-*]\s+\*\*(?P<id>[A-Z][A-Za-z]*\d+)\*\*.*?狀態：(?P<status>待決|已決)')


_HEADED_ID = re.compile(r'(?:^| > )(?P<id>[A-Z][A-Za-z]*\d+)\b[^>]*$')
_HEADED_STATUS = re.compile(r'^\s*[-*]\s+\*\*狀態\*\*：(?P<status>.*)$')


def parse_headed_registry(lines, doc, heading):
    """Entries written as headings (2026-12-07, v4 phase 1: the open-questions file).

    Each subsection of the registry section whose heading starts with an ID is one
    entry; its ``- **狀態**：`` line says pending (starts with 待) or decided. A
    subsection without that line is malformed, and the same ID under two
    headings is a duplicate; both are reported, not dropped.
    """
    entries, findings, found, seen = {}, [], False, {}
    for section, number, line in lines.get(doc, ()):
        if not re.search(heading, section):
            continue
        found = True
        head = _HEADED_ID.search(section)
        if not head:
            continue
        eid = head.group('id')
        if seen.setdefault(eid, section) != section:
            if (eid, 'dup') not in seen:
                seen[(eid, 'dup')] = True
                findings.append({'doc': doc, 'line': number, 'code': 'registry-duplicate-id', 'id': eid})
            continue
        status = _HEADED_STATUS.match(line)
        if status:
            entries[eid] = 'pending' if status.group('status').startswith('待') else 'decided'
    for eid, section in list(seen.items()):
        if isinstance(eid, str) and eid not in entries:
            first = min(n for s_, n, _ in lines.get(doc, ()) if s_ == section)
            findings.append({'doc': doc, 'line': first, 'code': 'registry-entry-malformed'})
    return entries, findings, found


def parse_registry(lines, doc, heading):
    """Entries of the registry section; a malformed entry is reported, not dropped.

    Only top-level bullets are entries. Indented sub-bullets under an entry are
    its detail (2026-11-10: the decided items' 採用理由／未選／暫緩 lines, Q7 (b)).
    """
    entries, findings, found = {}, [], False
    for section, number, line in lines.get(doc, ()):
        if not re.search(heading, section):
            continue
        found = True
        if not re.match(r'^[-*]\s+', line):
            continue
        entry = _ENTRY.match(line)
        if not entry:
            findings.append({'doc': doc, 'line': number, 'code': 'registry-entry-malformed'})
        elif entry.group('id') in entries:
            findings.append({'doc': doc, 'line': number, 'code': 'registry-duplicate-id',
                             'id': entry.group('id')})
        else:
            entries[entry.group('id')] = 'pending' if entry.group('status') == '待決' else 'decided'
    return entries, findings, found


def check_pending(lines, registry_doc, registry_heading, pending_sections, headed=False):
    parse = parse_headed_registry if headed else parse_registry
    entries, findings, found = parse(lines, registry_doc, registry_heading)
    unknown = [] if found else [(registry_doc, 'registry-section-missing')]
    ids = re.compile(r'\b(' + '|'.join(map(re.escape, entries)) + r')\b') if entries else None
    for place in pending_sections:
        doc = place['doc']
        if doc not in lines:
            unknown.append((doc, 'pending-doc-unreadable'))
            continue
        for section, number, line in lines[doc]:
            if not re.search(place['heading'], section) or not re.match(r'^\s*[-*]\s+', line):
                continue
            if re.match(r'^\s*[-*]\s+無[。.]?\s*$', line):
                continue
            cited = set(ids.findall(line)) if ids else set()
            if not cited:
                findings.append({'doc': doc, 'section': section, 'line': number,
                                 'code': 'pending-unregistered'})
            for cid in sorted(cited):
                if entries[cid] != 'pending':
                    findings.append({'doc': doc, 'section': section, 'line': number,
                                     'code': 'decided-still-pending', 'id': cid})
    if ids:
        listed = {(p['doc'], p['heading']) for p in pending_sections}
        for doc, rows in lines.items():
            for section, number, line in rows:
                if doc == registry_doc and re.search(registry_heading, section):
                    continue
                if any(doc == d and re.search(h, section) for d, h in listed):
                    continue
                if not PENDING_WORDS.search(line):
                    continue
                for cid in sorted(set(ids.findall(line))):
                    if entries[cid] == 'decided':
                        findings.append({'doc': doc, 'section': section, 'line': number,
                                         'code': 'decided-still-pending', 'id': cid})
    return findings, unknown


def check(docs, config):
    lines, skipped, unknown = _scan(docs, config.get('history', ()),
                                    config.get('scan_fences', ()))
    findings, more = check_rules(lines, config.get('rules', ()))
    unknown += more
    registry = config.get('registry')
    if registry:
        found, more = check_pending(lines, registry['doc'], registry['heading'],
                                    config.get('pending_sections', ()),
                                    registry.get('entries') == 'headings')
        findings += found
        unknown += more
    overall = '矛盾' if findings else '未知' if unknown else '未發現'
    return {'overall': overall, 'findings': findings, 'unknown': unknown, 'skipped': skipped,
            'note': '只比對宣告的規則表與待決登記；未發現不等於文件一致'}


# The deployment package's text. PROJECT-BOOTSTRAP.md was its committed build output until
# 2026-11-18 (decision v3 Q50); now the rules read its source, src/kit/kit.md and every
# template, joined by read_docs into one document under this name.
KIT_DOC = 'src/kit/'

# This repo's own declared table. Narrow on purpose: a pattern that also
# matches a sentence describing the old rule would turn history into a finding.
REPO_CONFIG = {
    'rules': [{
        'id': 'core-priority',
        'canonical': 'skill',
        'variants': {
            'skill': [r'核心優先序：SKILL', r'以同步的 ?(SKILL\.md|skill) ?為準'],
            'protocol': [r'(?<!宣稱)(衝突|兩者)[^。\n]{0,6}以(專案)?協定為準',
                         r'(?<!宣稱)協定優先於 ?(SKILL|skill)'],
        },
        'docs': ['README.md', 'AGENTS.md', KIT_DOC],
        'required_in': ['README.md', KIT_DOC],
    }, {
        'id': 'requirement-count',
        'canonical': '55',
        'variants': {
            '55': [r'(?<!\d)55 ?(個穩定需求 ?ID|條需求|個需求|項需求|個 F ?ID)'],
            'other': [r'(?<!\d)(?!55)\d{2} ?(個穩定需求 ?ID|條需求|個需求|項需求|個 F ?ID)'],
        },
        # 2026-12-07（v4 期 1）：需求數的權威是需求 v4 的需求表（55 個 F ID，現況索引照它）。
        # v4 的文件不重述這個數，所以沒有必須寫的地方；寫了而寫錯照樣抓。
        'docs': ['README.md', 'AGENTS.md', 'ARCHITECTURE.md', 'HANDOFF.md',
                 'docs/design/requirements.md', 'docs/design/implementation.md'],
    }, {
        # 2026-11-02／F12: the busy marker coordinates; it is not a mutual-exclusion lock.
        'id': 'busy-marker-not-lock',
        'canonical': 'signal',
        'variants': {
            'signal': [r'協調訊號，不是'],
            'lock': [r'(?<![不非、])是(一把|個)?互斥鎖'],
        },
        'required_in': [KIT_DOC],
    }, {
        # 2026-11-02／F15: the source marker's serial can run ahead of the version line.
        'id': 'serial-vs-version-line',
        'canonical': 'not-same',
        'variants': {
            'not-same': [r'不保證同號'],
            # One clause, no quote or bracket in between: quoting the old wording is not a claim.
            'same': [r'序號[^。\n「」（）]{0,12}(跟|與)[^。\n「」（）]{0,10}版本」?行'
                     r'[^。\n「」（）]{0,4}(?<!不保證)同(一個)?號'],
        },
        'docs': ['README.md', 'AGENTS.md', 'ARCHITECTURE.md', KIT_DOC],
        'required_in': ['AGENTS.md', KIT_DOC],
    }, {
        # AGENTS 專用規則 5: only a real change to the shared block or the handoff skill directory
        # bumps VERSION and the version line. 2026-11-21 (v3 Q57): the opening hook compares the
        # shared block's marker, so the older "skill only" wording became a stale claim.
        'id': 'version-follows-skill',
        'canonical': 'shared-and-skill',
        'variants': {
            'shared-and-skill': [r'共用制度或 ?`?\.claude/skills/handoff/`? ?的內容改了才跳 ?`?VERSION',
                                 r'VERSION`? ?只跟著 ?共用制度與 ?handoff skill 目錄'],
            'skill-only': [r'VERSION`? ?只跟著 ?`?SKILL\.md',
                           r'SKILL\.md`? ?真的改了內容才跳 ?`?VERSION',
                           # 2026-11-10: the skill became a directory of six files; same claim, new subject.
                           r'VERSION`? ?只跟著 ?handoff skill 目錄',
                           r'handoff/` 目錄裡的檔[^。\n]{0,40}真的改了內容才跳 ?`?VERSION'],
            # One clause again; "不跟著動" and quoted old wording stay out.
            'any-change': [r'(改|動)到?[^。\n「」（）]{0,8}(範本|hook|部署包)'
                           r'[^。\n「」（）]{0,8}(就|都)要?跳 ?`?VERSION(?!`?」)',
                           r'(?<!「)`?VERSION`? ?跟著 ?`?source'],
        },
        'docs': ['README.md', 'AGENTS.md', 'ARCHITECTURE.md', KIT_DOC],
        'required_in': ['AGENTS.md', KIT_DOC],
    }],
    # 2026-12-07（v4 期 1）：登記處是 v4 的待決事項檔「已登記」一節，每題一個標題。
    'registry': {'doc': 'docs/design/open-questions.md', 'heading': r'(^| > )已登記( > |$)',
                 'entries': 'headings'},
    'pending_sections': [{'doc': 'HANDOFF.md', 'heading': r'懸置事項'}],
    # Dated log lines and the decisions record state what was true then.
    'history': [{'doc': 'ARCHITECTURE.md', 'line': r'^> (最後更新：)?\d{4}-\d{2}-\d{2}'}],
    'scan_fences': [KIT_DOC],
}
REPO_DOCS = ('README.md', 'AGENTS.md', 'ARCHITECTURE.md', KIT_DOC, 'HANDOFF.md',
             # 2026-12-07（v4 期 1）：需求、實施計畫與待決登記處改讀 v4，v3 封存不讀。
             'docs/design/requirements.md', 'docs/design/implementation.md', 'docs/design/open-questions.md')


def read_docs(root, names):
    docs = {}
    for name in names:
        if name.endswith('/'):
            folder = Path(root) / name
            try:
                parts = [(folder / 'kit.md').read_text(encoding='utf-8')]
                parts += [p.read_text(encoding='utf-8') for p in sorted((folder / 'files').rglob('*.tmpl'))]
                docs[name] = '\n\n'.join(parts)
            except (OSError, UnicodeDecodeError):
                docs[name] = None
            continue
        try:
            docs[name] = (Path(root) / name).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            docs[name] = None
    return docs


def main(argv=None):
    root = Path(argv[0] if argv else Path(__file__).resolve().parents[2])
    result = check(read_docs(root, REPO_DOCS), REPO_CONFIG)
    for item in result['findings']:
        print('FINDING', item)
    for item in result['unknown']:
        print('UNKNOWN', item)
    for item in result['skipped']:
        print('SKIPPED', item)
    print(result['overall'], '—', result['note'])
    return {'未發現': 0, '未知': 1, '矛盾': 2}[result['overall']]


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
