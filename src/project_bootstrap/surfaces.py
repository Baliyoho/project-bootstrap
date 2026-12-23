"""F14: one shared contract for the session-start check, thin adapters per surface.

The contract: ``.bootstrap/hooks/git-freshness.sh`` runs at the project root and
prints the ``[git-check]``／``[handoff]`` lines; that text is the whole result.
Each surface reaches it through its own wiring file: Claude Code and Codex
run the wiring's ``command`` with a shell, from the project root or any folder
under it (``$(git rev-parse --show-cdup)``), and inject stdout as it is.
Antigravity runs from .agents/ and carries the same context in injectSteps.
Both transports are decoded before comparison.

``session_start`` runs one surface's real wiring for one project, and
``compare`` runs every surface on the same project state: the decoded texts
must be identical. A surface the capability matrix does not list, or marks
``未達成`` for the mechanism on this platform, is not run; it is reported as
unsupported with the matrix's reason.

Two more shared contracts follow below: the push reminder (exit code and stderr)
and the procedure entry (the instruction text and handoff skill each surface's
loader reaches, ``compare_procedure``).

What this does not show: that the tool itself fires the hook and puts the text
in front of the model (that needs the tool and a model call), and the Windows
``commandWindows``／``.cmd`` path. The run fetches from the project's origin.

Standard library only.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from project_bootstrap import capabilities

SKILL = 'skills/handoff/SKILL.md'
# In the order each loader prefers them. Claude Code 2.1.321 was measured on 2026-11-12:
# with a handoff skill in both places, the Skill tool and the skill list use the home
# copy. The Codex order is the documented one, not measured. (Moved here from the
# archived selftest module on 2026-11-18, decision v3 Q46.)
AG = ('antigravity-cli', 'antigravity-app')
AG_SKILLS = ('home:.gemini/config/' + SKILL, 'home:.agents/' + SKILL)
SKILLS = {'antigravity-cli': ('project:.agents/' + SKILL, 'home:.gemini/antigravity-cli/' + SKILL,
                              'home:.gemini/' + SKILL) + AG_SKILLS,
          'antigravity-app': ('project:.agents/' + SKILL,) + AG_SKILLS,
          'claude-code': ('home:.claude/' + SKILL, 'project:.claude/' + SKILL),
          'codex-cli': ('project:.agents/' + SKILL, 'home:.agents/' + SKILL, 'home:.codex/' + SKILL),
          'codex-app': ('project:.agents/' + SKILL, 'home:.agents/' + SKILL, 'home:.codex/' + SKILL)}
WIRING = {**dict.fromkeys(AG, '.agents/hooks.json'), 'claude-code': '.claude/settings.json', 'codex-cli': '.codex/hooks.json',
          'codex-app': '.codex/hooks.json'}


def _read(path):
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None


def _instructions(surface, project):
    if not (project / 'AGENTS.md').is_file():
        return {'ok': False, 'detail': '沒有 AGENTS.md'}
    if surface == 'claude-code' and (project / 'CLAUDE.md').exists():
        text = _read(project / 'CLAUDE.md')
        if text is None or '@AGENTS.md' not in [line.strip() for line in text.split('\n')]:
            return {'ok': False,
                    'detail': 'CLAUDE.md 沒有單獨一行 @AGENTS.md；Claude Code 有 CLAUDE.md 就不讀 AGENTS.md'}
    return {'ok': True, 'detail': 'AGENTS.md 在，指示檔指向它'}


def _hooks(surface, data):
    if not isinstance(data, dict):
        return None
    if surface in AG:
        group = data.get('project-handoff')
        return group if isinstance(group, dict) and group.get('enabled') is True else None
    return data.get('hooks')


def session_entries(surface, data):
    """The handler objects wired to SessionStart, or None when the shape is wrong."""
    hooks = _hooks(surface, data)
    if not isinstance(hooks, dict):
        return None
    if surface in AG:
        entries = hooks.get('SessionStart')
        return entries if isinstance(entries, list) and all(isinstance(h, dict) for h in entries) else None
    return [h for g in (hooks.get('SessionStart') or []) if isinstance(g, dict)
            for h in (g.get('hooks') or []) if isinstance(h, dict)]


def session_commands(surface, data):
    """POSIX commands wired to SessionStart, or None when the shape is wrong."""
    entries = session_entries(surface, data)
    if entries is None:
        return None
    return [e['command'] for e in entries
            if e.get('type') == 'command' and isinstance(e.get('command'), str)]


FRESHNESS = 'git-freshness.sh'
# Clock readings the hook prints; two surfaces run a minute apart must still compare equal.
STAMPS = ((re.compile(r'全綠 \d{4}-\d{2}-\d{2} \d{2}:\d{2}'), '全綠 <time>'),
          (re.compile(r'㊣　\d{2}\.\d{2}\.\d{2}'), '㊣　<time>'),
          # 2026-11-13 facts hook (v3 D12): the first line carries the clock twice.
          (re.compile(r'時間 \d{4}-\d{2}-\d{2} \d{2}:\d{2} [+-]\d{4}'), '時間 <time>'),
          (re.compile(r'session 名用 \d{2}\.\d{2}\.\d{2}'), 'session 名用 <time>'))
# A surface's own identity is what the hook may tell apart; the adapters must not.
TOOL_VARS = ('CLAUDECODE', 'CODEX_VERSION', 'CODEX_SESSION_ID')


class AdapterError(Exception):
    pass


def _shell():
    """The POSIX shell used to run a wiring's ``command``.

    ``/bin/sh`` is a path, and that path only exists on POSIX. On Windows the
    same shell ships with Git for Windows and is on PATH as ``sh``／``bash``;
    the wiring's ``command`` is the same POSIX line either way. 2026-11-16, on
    Windows: the hardcoded path raised ``FileNotFoundError [WinError 2]`` in
    every push-reminder and session-start comparison (12 of them), so the
    surfaces could not be compared at all on this platform.
    """
    if os.name != 'nt':
        return '/bin/sh'
    found = shutil.which('sh') or shutil.which('bash')
    if not found:
        raise AdapterError('Windows 上找不到 sh 或 bash：需要 Git for Windows 的 Git Bash 在 PATH 上')
    return found


def _command(surface, project):
    """The one wired command that runs the check."""
    try:
        data = json.loads((Path(project) / WIRING[surface]).read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeDecodeError):
        raise AdapterError('%s: %s 讀不到或不是 JSON' % (surface, WIRING[surface]))
    found = [c for c in (session_commands(surface, data) or []) if FRESHNESS in c]
    if len(found) != 1:
        raise AdapterError('%s: SessionStart 接到 %s 的命令有 %d 條' % (surface, FRESHNESS, len(found)))
    return found[0]


def session_start(surface, project, env, subdir=''):
    """Run one surface's real wiring; {'exit', 'raw', 'text'}.

    ``subdir`` is where the session was opened, under the project root.
    """
    project = Path(project)
    cwd = project / subdir
    payload = json.dumps({'hook_event_name': 'SessionStart', 'cwd': str(cwd)})
    if surface in AG:
        payload = json.dumps({'hookEventName': 'SessionStart', 'cwd': str(cwd)})
        cwd = project / '.agents'
    command = _command(surface, project)
    try:
        done = subprocess.run([_shell(), '-c', command], cwd=cwd, env=env,
                              input=payload, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise AdapterError('%s: 逾時' % surface)
    result = {'exit': done.returncode, 'raw': done.stdout, 'stderr': done.stderr, 'text': done.stdout}
    if surface in AG:
        try:
            result['text'] = json.loads(done.stdout)['injectSteps'][0]['systemMessage']['systemMessage']
        except (ValueError, IndexError, KeyError, TypeError) as exc:
            raise AdapterError('%s: SessionStart 沒有注入開場事實' % surface) from exc
    elif done.stdout.startswith('{'):
        envelope = json.loads(done.stdout)
        if 'hookSpecificOutput' in envelope:
            result['text'] = envelope['hookSpecificOutput']['additionalContext']
    return result


def normalise(text):
    for pattern, stamp in STAMPS:
        text = pattern.sub(stamp, text)
    return text


def neutral_env(base=None):
    """The caller's environment without any tool's identity variables."""
    env = dict(os.environ if base is None else base)
    for name in TOOL_VARS:
        env.pop(name, None)
    return env


def compare(project, surfaces, env, matrix=None, platform=None, subdir=''):
    """Run every supported surface on the same project state; equal means identical decoded text."""
    matrix = matrix if matrix is not None else capabilities.read_matrix()
    runs, unsupported = {}, {}
    for surface in surfaces:
        why = capabilities.unsupported(matrix, surface, 'session-start-hook', platform)
        if why:
            unsupported[surface] = why
            continue
        result = session_start(surface, project, env, subdir)
        result['text'] = normalise(result['text'])
        runs[surface] = result
    texts = {r['text'] for r in runs.values()}
    exits = {r['exit'] for r in runs.values()}
    # Neither tool shows a SessionStart hook's stderr to the model, so a hook that writes
    # stderr says something one run may show and another may not: not equivalent.
    quiet = all(not r.get('stderr') for r in runs.values())
    return {'equal': len(texts) <= 1 and exits <= {0} and quiet, 'runs': runs, 'unsupported': unsupported}


# The push reminder (3.11) is the second shared check. Its contract is the exit
# code (2 blocks the tool call) and stderr (what the model is shown). Claude Code
# and Codex wire it to PreToolUse.
PUSH = 'pre-push-handoff.sh'


def _push_handler(surface, project):
    """(matcher or None, command) of the one PreToolUse handler that runs the push reminder."""
    wiring = WIRING[surface]
    try:
        data = json.loads((Path(project) / wiring).read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeDecodeError):
        raise AdapterError('%s: %s 讀不到或不是 JSON' % (surface, wiring))
    hooks = _hooks(surface, data)
    groups = hooks.get('PreToolUse') if isinstance(hooks, dict) else None
    found = [(group.get('matcher'), handler['command'])
             for group in (groups if isinstance(groups, list) else []) if isinstance(group, dict)
             for handler in (group.get('hooks') or []) if isinstance(handler, dict)
             if handler.get('type') == 'command' and PUSH in str(handler.get('command', ''))]
    if len(found) != 1:
        raise AdapterError('%s: PreToolUse 接到 %s 的命令有 %d 條，要恰好 1 條' % (surface, PUSH, len(found)))
    return found[0]


def _matches(matcher, tool):
    """Both tools: no matcher, "" or "*" is every call; otherwise a regex on the whole tool name."""
    if matcher in (None, '', '*'):
        return True
    return re.fullmatch(matcher, tool) is not None


def pre_tool_use(surface, project, env, payload, subdir=''):
    """Run one surface's push-reminder wiring for one tool call; {'ran', 'exit', 'stderr'}."""
    matcher, command = _push_handler(surface, project)
    if surface in AG and payload.get('tool_name') in ('Bash', 'PowerShell'):
        payload = dict(payload, tool_name='run_command')
    if not _matches(matcher, str(payload.get('tool_name', ''))):
        return {'ran': False, 'exit': 0, 'stderr': ''}
    cwd = Path(project) / subdir
    body = json.dumps(dict(payload, hook_event_name='PreToolUse', cwd=str(cwd)), ensure_ascii=False)
    if surface in AG:
        call = {'name': payload['tool_name'], 'args': {'CommandLine': payload['tool_input']['command']}}
        body = json.dumps({'hookEventName': 'PreToolUse', 'cwd': str(cwd), 'toolCall': call})
        cwd = Path(project) / '.agents'
    try:
        done = subprocess.run([_shell(), '-c', command], cwd=cwd, env=env, input=body,
                              capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise AdapterError('%s: 逾時' % surface)
    if surface in AG:
        try:
            reply = json.loads(done.stdout)
        except ValueError as exc:
            raise AdapterError('%s: PreToolUse 回傳無效 JSON' % surface) from exc
        if done.returncode or done.stderr:
            raise AdapterError('%s: PreToolUse 執行失敗' % surface)
        if isinstance(reply, dict) and reply.get('decision') == 'deny' and reply.get('reason'):
            return {'ran': True, 'exit': 2, 'stderr': reply['reason']}
        # CLI 1.5.25 rejected an empty object. Auto-approval also changes the permission contract.
        if reply != {'decision': 'allow'}:
            raise AdapterError('%s: PreToolUse 回傳未知判定' % surface)
    return {'ran': True, 'exit': done.returncode, 'stderr': done.stderr}


def compare_push(project, surfaces, env, payload, matrix=None, platform=None, subdir=''):
    """The same tool call on every supported surface; equal means the same exit code and stderr."""
    matrix = matrix if matrix is not None else capabilities.read_matrix()
    runs, unsupported = {}, {}
    for surface in surfaces:
        why = capabilities.unsupported(matrix, surface, 'pre-push-hook', platform)
        if why:
            unsupported[surface] = why
            continue
        runs[surface] = pre_tool_use(surface, project, env, payload, subdir)
    outcomes = {(r['exit'], r['stderr']) for r in runs.values()}
    return {'equal': len(outcomes) <= 1, 'runs': runs, 'unsupported': unsupported}


# The procedure itself is the third shared thing. Every surface must reach the same
# instruction text (AGENTS.md, directly or through CLAUDE.md's import; GEMINI.md is not
# supported since 2026-11-17)
# and, through its own skill loader, the same handoff skill: the same description the
# loader matches against, and the same entry and mode files. A pointer skill
# (.agents/skills/) is followed to the file it names; its description is the
# authoritative one with a fixed lead in front (3.16: written out in full).
POINTER = re.compile(r'權威版：\*{0,2}\[[^\]]*\]\(([^)\s]+)\)')


def _frontmatter(text):
    lines = text.split('\n')
    if not lines or lines[0].strip() != '---' or '---' not in [l.strip() for l in lines[1:]]:
        return None
    end = [l.strip() for l in lines[1:]].index('---') + 1
    fields = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(':')
        if sep and key.strip():
            fields[key.strip()] = value.strip()
    return fields


def _skill_entry(surface, project, home):
    """(label, path) of the first handoff skill the surface's loader finds."""
    for entry in SKILLS[surface]:
        where, relative = entry.split(':', 1)
        path = (project if where == 'project' else home) / relative
        if path.is_file():
            return ('專案 ' if where == 'project' else '家目錄 ~/') + relative, path
    raise AdapterError('%s: 找不到 handoff skill' % surface)


def procedure(surface, project, home):
    """What one surface reaches: {'entry', 'instructions', 'description', 'files'}."""
    project, home = Path(project), Path(home)
    check = _instructions(surface, project)
    if not check['ok']:
        raise AdapterError('%s: %s' % (surface, check['detail']))
    instructions = _read(project / 'AGENTS.md')
    label, path = _skill_entry(surface, project, home)
    text = _read(path)
    meta = _frontmatter(text or '')
    if not meta or meta.get('name') != 'handoff' or not meta.get('description'):
        raise AdapterError('%s: %s 的 frontmatter 沒有 name: handoff 與 description' % (surface, label))
    description = meta['description']
    link = POINTER.search(text)
    if link:
        target = (path.parent / link.group(1)).resolve()
        if not target.is_file():
            raise AdapterError('%s: %s 指向的 %s 不存在' % (surface, label, link.group(1)))
        path = target
    files = {f.name: _read(f) for f in sorted(path.parent.glob('*.md'))}
    return {'entry': label, 'instructions': instructions, 'description': description, 'files': files}


def compare_procedure(project, surfaces, home, matrix=None, platform=None):
    """Every supported surface on the same project; 'differ' names the parts that are not identical."""
    matrix = matrix if matrix is not None else capabilities.read_matrix()
    runs, unsupported = {}, {}
    for surface in surfaces:
        why = capabilities.unsupported(matrix, surface, 'reads-agents-md', platform)
        if why:
            unsupported[surface] = why
            continue
        runs[surface] = procedure(surface, project, home)
    differ = [part for part in ('instructions', 'description', 'files')
              if len({json.dumps(r[part], sort_keys=True, ensure_ascii=False) for r in runs.values()}) > 1]
    return {'equal': not differ, 'differ': differ, 'runs': runs, 'unsupported': unsupported}
