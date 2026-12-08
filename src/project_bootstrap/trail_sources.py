"""F6／F7／F8 on this repo's own documents, read in place.

The documents stay the single home of each fact; these adapters only lift
records out of them so ``trail`` can check them:

- ``routes_from_history``: each bullet of the history file's ``放棄的路線``
  section (found by name) is a rejected route: the bold lead is the route, the
  rest why it was dropped, and the last date in it when (v4 F7);
- ``roadmap_from_plan``: the plan's phase table (the ``分期`` section, found by
  name; rows ``N 名稱``) gives the milestones; their status comes from the
  caller, because the phase table holds no progress (v4 F8);
- ``deferrals_from_plan``: each row of the plan's ``暫緩與另案`` table is a
  route this plan does not take, its last column the condition and reason;
- ``absences_from_architect``: each bullet of ARCHITECTURE's "deliberately
  absent" section whose bold lead says something is not installed is an
  accepted decision; the rest of the bullet is its rationale and the last
  date in the bold lead (else the first in the bullet) its date. A bullet
  with no date yields an empty date, which ``check_decisions`` reports.
- ``rules_from_agents``: each "why" link in AGENTS.md or an operation recipe
  (``.claude/skills/<name>/``) is a rule citing the docs/rationale.md section it
  points to (2026-11-18, v3 Q48: the reasons file moved from the root
  AGENTS-reasons.md, so a link is ``docs/rationale.md#x`` from the root and
  ``rationale.md#x`` from docs/; 2026-12-08, Q66: the maintenance manual became
  recipes, which link ``../../../docs/rationale.md#x``);
  each section is an accepted decision dated by the earliest date written in it (v4 F6).
- ``decisions_from_history``: each ``- **YYYY-MM-DD 標題**`` bullet of the
  history file's ``決策紀錄`` section is a decision dated by its lead; a
  ``（已取代 → <later lead>）`` marker makes it superseded by that bullet.

2026-12-07 (v4 phase 1): the readers of the v3 decision book and plan (the
constraint table, the route table, the non-goals and the Q-numbered decision
record) were replaced by the v4 readers above; v4 F6 leaves the requirement
table's entries out of the reason trail, so the constraint reader was retired.

A document whose expected section is missing yields no records, which the
checks then report (a roadmap with no open milestone) or the caller's counts
catch, instead of passing.
"""
import re


def _section(text, heading):
    match = re.search(r'^(#{2,3}) ' + heading + r'.*$', text, re.MULTILINE)
    if not match:
        return '', None
    level = len(match.group(1))
    rest = text[match.end():]
    end = re.search(r'^#{2,%d} ' % level, rest, re.MULTILINE)
    return (rest[:end.start()] if end else rest), match.group(0)


def _rows(block):
    """Rows of the first table in ``block``, header dropped."""
    rows, started = [], False
    for line in block.splitlines():
        if not line.startswith('|'):
            if started:
                break
            continue
        started = True
        if not re.match(r'^\|[\s|:-]+\|$', line):
            rows.append([cell.strip() for cell in line.strip('|').split('|')])
    return rows[1:]


_ABSENT = re.compile(r'沒有|不裝|刻意不')
_DAY = re.compile(r'\d{4}-\d{2}-\d{2}')


def absences_from_architect(text):
    body, _ = _section(text, r'這個 repo 刻意沒有的東西')
    decisions = []
    for item in re.findall(r'^- \*\*(.+)$', body, re.MULTILINE):
        lead, _, rest = item.partition('**')
        if not _ABSENT.search(lead):
            continue
        days = _DAY.findall(lead) or _DAY.findall(rest)[:1]
        decisions.append({'id': f'architect-absent-{len(decisions) + 1}',
                          'title': lead.strip(), 'status': 'accepted',
                          'date': days[-1] if days else '',
                          'baseline': 'ARCHITECTURE「這個 repo 刻意沒有的東西」',
                          'rationale': rest.strip()})
    return decisions


def roadmap_from_plan(text, status):
    body, _ = _section(text, r'[\d.]*\s*分期')
    milestones = []
    for row in _rows(body):
        phase = re.fullmatch(r'(\d+) \S.*', row[0])
        if phase and len(row) == 4:
            milestones.append({'id': 'phase-' + phase.group(1), 'goal': row[1], 'exit': row[3],
                               'status': status.get('phase-' + phase.group(1), 'planned')})
    return milestones


def routes_from_history(text):
    """Each bullet of the history file's ``放棄的路線`` section is a rejected route (v4 F7)."""
    body, _ = _section(text, r'放棄的路線')
    decisions = []
    for item in re.findall(r'^- \*\*(.+)$', body, re.MULTILINE):
        title, _, rest = item.partition('**')
        days = _DAY.findall(rest)
        decisions.append({'id': 'route-%d' % (len(decisions) + 1), 'title': title.strip(),
                          'status': 'rejected', 'date': days[-1] if days else '',
                          'baseline': '歷史紀錄「放棄的路線」',
                          'rationale': rest.lstrip('：:').strip()})
    return decisions


def deferrals_from_plan(text, date):
    """Each row of the plan's ``暫緩與另案`` table is a route not taken now, with its condition."""
    body, _ = _section(text, r'暫緩與另案')
    decisions = []
    for row in _rows(body):
        if len(row) != 3:
            continue
        decisions.append({'id': 'plan-deferral-%d' % (len(decisions) + 1), 'title': row[0],
                          'status': 'rejected', 'date': date,
                          'baseline': '實施計畫「暫緩與另案」', 'rationale': row[2]})
    return decisions


_ANCHOR = re.compile(r'^<a id="([a-z0-9-]+)"></a>\n', re.MULTILINE)
_WHY = re.compile(r'\[為什麼\]\((?:\.\./)*(?:docs/)?rationale\.md#([a-z0-9-]+)\)')


def rules_from_agents(agents, reasons):
    """AGENTS.md rules and the docs/rationale.md sections their "why" links name.

    Every ``[為什麼](docs/rationale.md#x)`` (or ``rationale.md#x``) link is one rule citing
    decision ``reasons#x``. Every ``<a id="x">`` section of the reasons file is
    one accepted decision: its heading is the title, the rest its rationale,
    and its date the earliest one written in it (the first time the reason
    was recorded). A section with no date yields an empty date, which
    ``check_decisions`` reports; a link to a missing section is reported by
    ``check_rules``.
    """
    parts = _ANCHOR.split(reasons)
    decisions = []
    for anchor, body in zip(parts[1::2], parts[2::2]):
        heading = re.match(r'\s*## (.+)\n', body)
        rationale = body[heading.end():].strip() if heading else body.strip()
        days = sorted(_DAY.findall(rationale))
        decisions.append({'id': 'reasons#' + anchor,
                          'title': heading.group(1).strip() if heading else '',
                          'status': 'accepted', 'date': days[0] if days else '',
                          'baseline': 'docs/rationale.md', 'rationale': rationale})
    rules = [{'id': 'agents#' + anchor, 'decision': 'reasons#' + anchor}
             for anchor in _WHY.findall(agents)]
    return rules, decisions


_LEAD = re.compile(r'^- \*\*(\d{4}-\d{2}-\d{2}) ([^*]+)\*\*(.*)$')
_REPLACED_BY = re.compile(r'^（已取代 → ([^）]+)）')


def decisions_from_history(text):
    """Bullets of the history file's ``決策紀錄`` section (v4; 2026-12-07 replaced the v3 reader).

    The id is ``history:<date> <title>`` from the bold lead; the rest of the bullet
    is the rationale. A ``（已取代 → <date> <title>）`` marker right after the lead
    makes the decision superseded by that bullet, which then supersedes it; a
    marker naming no bullet is left dangling for ``check_decisions`` to report.
    """
    body, _ = _section(text, r'決策紀錄')
    decisions = []
    for line in body.splitlines():
        lead = _LEAD.match(line)
        if not lead:
            continue
        day, title, rest = lead.group(1), lead.group(2).strip(), lead.group(3)
        decision = {'id': 'history:%s %s' % (day, title), 'title': title, 'status': 'accepted',
                    'date': day, 'baseline': '歷史紀錄「決策紀錄」'}
        replaced = _REPLACED_BY.match(rest)
        if replaced:
            decision.update(status='superseded', superseded_by='history:' + replaced.group(1).strip())
            rest = rest[replaced.end():]
        decision['rationale'] = re.sub(r'^（[^）]*）', '', rest).lstrip('：:').strip()
        decisions.append(decision)
    by_id = {d['id']: d for d in decisions}
    for d in decisions:
        newer = by_id.get(d.get('superseded_by'))
        if newer is not None and 'supersedes' not in newer:
            newer['supersedes'] = d['id']
    return decisions
