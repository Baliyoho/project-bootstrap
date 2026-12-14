"""Validate complete stable-ID coverage; the requirements document stays authority."""
import itertools
import json
import re


# Sub-items a row must carry in ``parts``. v4 has none: F11 (b) retired, F43 split into
# F43a／F43b, F13 is one requirement (2026-12-07, v4 phase 1: the index reads v4).
SUBITEMS = {}
STATES = {'通過', '不通過', '未驗證', '不適用'}
# 2026-12-13 (Q86): which handoff-ab cells prove which requirement, and the latest result of each cell.
CELLS = 'experiments/handoff-ab/cells.json'
GRID = tuple(itertools.product(('claude', 'codex'), ('macos', 'windows')))


def requirement_ids(text):
    """F IDs of the requirement tables: rows that open with an item number and an F ID.

    2026-12-07 (v4 phase 1): v4 spreads its requirements over several sections, each
    row ``| 項次 | ID | …``; the D rows and tables without an item number are not F
    requirements. No such row yields no IDs, which ``validate`` then reports as a
    mismatch instead of passing.
    """
    return re.findall(r'^\| \d+ \| (F\d+[ab]?) \|', text, re.MULTILINE)


def item_numbers(text):
    """{ID: 項次} of every numbered row, D rows included; the requirement tables are the authority."""
    return {ident: int(number) for number, ident in
            re.findall(r'^\| (\d+) \| ([FD]\d+[ab]?) \|', text, re.MULTILINE)}


# 「46／F53」 or 「項次 46（F53）」. A zero-padded number (「02／F15」) is an old audit round, not an item number.
PAIR = re.compile(r'(?<![0-9A-Za-z])([1-9]\d*)／([FD]\d+[ab]?)(?![0-9A-Za-z])|項次 ?([1-9]\d*)（([FD]\d+[ab]?)）')


def pair_problems(text, numbers):
    """Item number and ID written together but not on the same requirement row."""
    problems = []
    for found in PAIR.finditer(text):
        number, ident = (found[1], found[2]) if found[1] else (found[3], found[4])
        if numbers.get(ident) != int(number):
            actual = numbers.get(ident)
            problems.append('「%s」：%s' % (found[0], '%s 是項次 %d' % (ident, actual) if actual else '沒有 ' + ident))
    return problems


def load_ledger(root):
    try:
        ledger = json.loads((root / CELLS).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return ledger if isinstance(ledger, dict) else None


def pass_problems(row, ledger):
    """Why this row may not say 通過 (Q86); empty when the ledger backs the claim.

    Each mapped scenario needs all four cells (tool × platform), latest result PASS, template
    not outdated. Scenarios judged from the reply also need every cell read by a person.
    """
    if ledger is None:
        return ['讀不到各格結果 ' + CELLS]
    need = ledger.get('needs', {}).get(row.get('id')) or {}
    state, reviewed, checks = (need.get(k, []) for k in ('state', 'reviewed', 'checks'))
    if not (state or reviewed or checks):
        return ['對應表沒有這個 ID']
    cells = {}
    problems = []
    for cell in ledger.get('cells', []):
        key = (cell.get('scenario'), cell.get('tool'), cell.get('platform'))
        if key in cells:
            problems.append('重複的格：%s／%s／%s' % key)
        cells[key] = cell
    for scenario in sorted(set(state) | set(reviewed)):
        for tool, platform in GRID:
            cell = cells.get((scenario, tool, platform))
            name = '%s／%s／%s' % (scenario, tool, platform)
            if cell is None:
                problems.append('缺格：' + name)
                continue
            if cell.get('verdict') != 'PASS':
                problems.append('不是 PASS：' + name)
            if cell.get('stale'):
                problems.append('範本已過期：' + name)
            if scenario in reviewed and cell.get('reviewed') is not True:
                problems.append('沒有人工核對：' + name)
    cited = {item.get('path') for item in row.get('evidence', [])}
    problems.extend('證據沒列：' + path for path in checks if path not in cited)
    return problems


def validate(data, requirements, root):
    errors = []
    ids = requirement_ids(requirements)
    rows = data.get('requirements', [])
    numbers = item_numbers(requirements)
    observed = [row.get('id') for row in rows]
    if len(ids) != len(set(ids)) or set(observed) != set(ids) or len(observed) != len(ids):
        errors.append('需求 ID 缺漏、重複或多出；以需求文件的需求表為準')
    for row in rows:
        for key in ('scope', 'origin', 'unknown', 'next'):
            if not row.get(key):
                errors.append(f'{row.get("id")} 缺 {key}')
        if row.get('result') not in STATES:
            errors.append(f'{row.get("id")} 結果無效')
        for number in re.findall(r'項次 ?(\d+)', '%s %s' % (row.get('origin'), row.get('scope'))):
            if numbers.get(row.get('id')) != int(number):
                errors.append(f'{row.get("id")} 寫成項次 {number}，需求表是 {numbers.get(row.get("id"))}')
        expected = set(SUBITEMS.get(row.get('id'), ()))
        if set(row.get('parts', {})) != expected:
            errors.append(f'{row.get("id")} 子項缺漏或多出')
        checks = [row] + list(row.get('parts', {}).values())
        for item in checks:
            if item.get('result') not in STATES or not item.get('scope'):
                errors.append(f'{row.get("id")} 子項結果／範圍無效')
            # 「通過」 is checked against the cell ledger, not taken from the string (Q86).
            # Sub-items have no mapping of their own, so they cannot claim it.
            if item.get('result') == '通過':
                problems = pass_problems(row, load_ledger(root)) if item is row else ['子項沒有對應']
                errors.extend(f'{row.get("id")} 不能標「通過」：{problem}' for problem in problems)
            for evidence in item.get('evidence', []):
                path = evidence.get('path', '')
                if not path or path.startswith('/') or '..' in path.split('/'):
                    errors.append(f'{row.get("id")} 證據路徑無效')
                elif not (root / path).is_file():
                    errors.append(f'{row.get("id")} 證據不可取得：{path}')
                if not evidence.get('scope'):
                    errors.append(f'{row.get("id")} 證據缺範圍')
    return errors
