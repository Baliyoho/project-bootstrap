"""The capability matrix (F47): what each tool's mechanisms actually achieve.

``src/kit/capabilities.json`` is the only home for it. ``tools/build_kit.py``
renders the deployment package's table from it, so the table is a view, not a
second copy.

Shape (schema 2, implementation plan I12): one column per tool, grouping the two
Antigravity surfaces; each mechanism has one row per operating system (macOS,
Windows). Every tool × platform × mechanism has exactly one cell, and a cell
holds one of the three verdicts of D2:

- ``通過`` and ``未達成`` must carry ``evidence``: what was run, when, on which
  version; only mechanical means count (D13), a vendor document is not evidence;
- ``未驗證`` may carry a ``note`` saying what is missing.

``unsupported`` tells the surface comparison (``surfaces.py``) which runs to
skip: a tool the matrix does not list, or a cell marked ``未達成``. ``未驗證``
is still run.

Standard library only (Python 3.12+, the repo-wide floor): build_kit.py imports it.
"""
import argparse
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
MATRIX = ROOT / 'src' / 'kit' / 'capabilities.json'
VERDICTS = ('通過', '未達成', '未驗證')
TABLE_RE = re.compile(r'^<!-- kit-table: (\S+) -->$')
TABLE = 'tools'
CELL_KEYS = {'mechanism', 'tool', 'platform', 'status', 'evidence', 'note'}
# surfaces.py names surfaces by product; the matrix by tool. The desktop app is deferred (phase 3).
SURFACE_TOOL = {'claude-code': 'claude-code', 'codex-cli': 'codex', 'codex-app': 'codex',
                'antigravity-cli': 'antigravity-cli', 'antigravity-app': 'antigravity-app'}


class MatrixError(Exception):
    pass


def _need(condition, message):
    if not condition:
        raise MatrixError(message)


def _text(value, where):
    _need(isinstance(value, str) and value.strip(), where + ' must be non-empty text')
    _need('\n' not in value and '|' not in value, where + ' cannot hold a newline or |')
    return value


def _names(data, key):
    table = data[key]
    _need(isinstance(table, dict) and table, '%s must be a non-empty object' % key)
    for name, label in table.items():
        _text(label, '%s %s' % (key, name))
    return table


def validate(data):
    """Check the shape and that every tool × platform × mechanism has exactly one cell."""
    _need(isinstance(data, dict) and data.get('schema') == 2, 'schema must be 2')
    _need(set(data) == {'schema', 'tools', 'platforms', 'mechanisms', 'cells'},
          'top-level keys must be schema, tools, platforms, mechanisms, cells')
    tools, platforms, mechanisms = (_names(data, k) for k in ('tools', 'platforms', 'mechanisms'))
    _need(len(tools) == 4, 'the matrix has exactly four surfaces')
    _need(isinstance(data['cells'], list), 'cells must be a list')
    seen = set()
    for cell in data['cells']:
        _need(isinstance(cell, dict) and set(cell) <= CELL_KEYS, 'cell has unknown keys: %r' % (cell,))
        key = (cell.get('mechanism'), cell.get('tool'), cell.get('platform'))
        where = 'cell %s/%s/%s' % key
        _need(key[0] in mechanisms and key[1] in tools and key[2] in platforms, where + ' names an unknown row or column')
        _need(key not in seen, where + ' appears twice')
        seen.add(key)
        status = cell.get('status')
        _need(status in VERDICTS, where + ' status must be one of ' + '、'.join(VERDICTS))
        if status == '未驗證':
            _need('evidence' not in cell, where + ' is 未驗證, so it cannot carry evidence; say what is missing in note')
        else:
            _text(cell.get('evidence'), where + ' evidence')
        if 'note' in cell:
            _text(cell['note'], where + ' note')
    missing = [m + '/' + t + '/' + p for m in mechanisms for t in tools for p in platforms
               if (m, t, p) not in seen]
    _need(not missing, 'cells missing: ' + ', '.join(missing))
    return data


def load(text):
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise MatrixError('capabilities.json is not JSON: %s' % exc)
    return validate(data)


def read_matrix(path=MATRIX):
    with open(path, encoding='utf-8', newline='') as handle:
        return load(handle.read())


def cell(data, tool, platform, mechanism):
    return next(c for c in data['cells']
                if (c['mechanism'], c['tool'], c['platform']) == (mechanism, tool, platform))


def _cell_text(entry):
    detail = entry.get('evidence') or entry.get('note')
    return '%s：%s' % (entry['status'], detail) if detail else entry['status']


def render_table(data):
    """Markdown lines: mechanism × platform rows, one column per tool."""
    columns = {}
    for tool, name in data['tools'].items():
        label = 'Antigravity' if tool in ('antigravity-cli', 'antigravity-app') else name
        columns.setdefault(label, []).append(tool)
    out = ['| 機制 | ' + ' | '.join(columns) + ' |', '|---|' + '---|' * len(columns)]
    for mechanism, label in data['mechanisms'].items():
        for platform, name in data['platforms'].items():
            row = []
            for group in columns.values():
                parts = []
                for tool in group:
                    prefix = data['tools'][tool].removeprefix('Antigravity ') + '：' if len(group) > 1 else ''
                    parts.append(prefix + _cell_text(cell(data, tool, platform, mechanism)))
                row.append('<br>'.join(parts))
            out.append('| %s（%s） | %s |' % (label, name, ' | '.join(row)))
    return out


def render_tables(prose, data):
    """Replace the one ``<!-- kit-table: tools -->`` line; it must appear exactly once."""
    out, used = [], 0
    for line in prose.split('\n'):
        match = TABLE_RE.match(line)
        if not match:
            out.append(line)
            continue
        _need(match.group(1) == TABLE, 'unknown kit-table: ' + match.group(1))
        used += 1
        out.extend(render_table(data))
    _need(used == 1, 'kit-table: %s must be used exactly once, found %d' % (TABLE, used))
    return '\n'.join(out)


def this_platform():
    """The matrix's row for the machine running the check (only the two platforms of D8)."""
    return 'windows' if os.name == 'nt' else 'macos'


def unsupported(data, surface, mechanism, platform=None):
    """Why this surface is not run for the mechanism, or None when it should be run."""
    tool = SURFACE_TOOL.get(surface)
    if tool is None or tool not in data['tools']:
        return '能力表不列 %s' % surface
    entry = cell(data, tool, platform or this_platform(), mechanism)
    if entry['status'] == '未達成':
        return '能力表標未達成：' + entry['evidence']
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description='Print the capability matrix as the kit renders it.')
    parser.parse_args(argv)
    try:
        lines = render_table(read_matrix())
    except (MatrixError, OSError) as exc:
        print('capabilities: %s' % exc, file=sys.stderr)
        return 2
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main())
