"""Validate complete stable-ID coverage; the requirements document stays authority."""
import re


# Sub-items a row must carry in ``parts``. v4 has none: F11 (b) retired, F43 split into
# F43a／F43b, F13 is one requirement (2026-12-07, v4 phase 1: the index reads v4).
SUBITEMS = {}
STATES = {'通過', '不通過', '未驗證', '不適用'}


def requirement_ids(text):
    """F IDs of the requirement tables: rows that open with an item number and an F ID.

    2026-12-07 (v4 phase 1): v4 spreads its requirements over several sections, each
    row ``| 項次 | ID | …``; the D rows and tables without an item number are not F
    requirements. No such row yields no IDs, which ``validate`` then reports as a
    mismatch instead of passing.
    """
    return re.findall(r'^\| \d+ \| (F\d+[ab]?) \|', text, re.MULTILINE)


def validate(data, requirements, root):
    errors = []
    ids = requirement_ids(requirements)
    rows = data.get('requirements', [])
    observed = [row.get('id') for row in rows]
    if len(ids) != len(set(ids)) or set(observed) != set(ids) or len(observed) != len(ids):
        errors.append('需求 ID 缺漏、重複或多出；以需求文件的需求表為準')
    for row in rows:
        for key in ('scope', 'origin', 'unknown', 'next'):
            if not row.get(key):
                errors.append(f'{row.get("id")} 缺 {key}')
        if row.get('result') not in STATES:
            errors.append(f'{row.get("id")} 結果無效')
        expected = set(SUBITEMS.get(row.get('id'), ()))
        if set(row.get('parts', {})) != expected:
            errors.append(f'{row.get("id")} 子項缺漏或多出')
        checks = [row] + list(row.get('parts', {}).values())
        for item in checks:
            if item.get('result') not in STATES or not item.get('scope'):
                errors.append(f'{row.get("id")} 子項結果／範圍無效')
            # The index takes no "通過": handoff-ab has no per-ID mapping yet (v4 phase 0
            # inventory). A future promotion must add independently checked
            # evidence, not just flip the result string.
            if item.get('result') == '通過':
                errors.append(f'{row.get("id")} 索引不接受「通過」宣稱')
            for evidence in item.get('evidence', []):
                path = evidence.get('path', '')
                if not path or path.startswith('/') or '..' in path.split('/'):
                    errors.append(f'{row.get("id")} 證據路徑無效')
                elif not (root / path).is_file():
                    errors.append(f'{row.get("id")} 證據不可取得：{path}')
                if not evidence.get('scope'):
                    errors.append(f'{row.get("id")} 證據缺範圍')
    return errors
