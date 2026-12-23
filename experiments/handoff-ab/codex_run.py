#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the v3 full skeleton with Codex on the existing handoff-ab fixtures.

One invocation runs one cell. The exec JSONL has no quota window, so the gate
before each call reads the last session record in the isolated CODEX_HOME; a
fresh work area has none yet, so check the account's usage before the first cell.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import batch
import build
import score
from common import (ARMS, BUDGET, PROMPTS, REPEATS, SCENARIOS, TIMEOUT,
                    ancestor_problems, lab_root, prepare_root, run_env)

MODEL = 'gpt-6.3-astra'
ARM = 'full'


def codex_bin():
    found = shutil.which('codex')
    if not found:
        raise SystemExit('找不到 codex 執行檔')
    return found


def codex_identity():
    """實際執行的 CLI 路徑與版本。2026-11-16：同一台 Mac 有兩個內附版本（0.167 與 0.169），
    hook 行為不同，事後才發現；每格都記下來，不同版本的結果才不會混著比。"""
    path = os.path.realpath(codex_bin())
    out = subprocess.run([path, '--version'], capture_output=True, encoding='utf-8',
                         errors='replace', timeout=20)
    return {'path': path, 'version': (out.stdout or out.stderr).strip() or 'unknown'}


def codex_home(root):
    return root / 'codex-home'


def subject_env(root):
    env = run_env(root)
    env.pop('CLAUDE_CONFIG_DIR', None)
    env['CODEX_HOME'] = str(codex_home(root))
    for key in ('OPENAI_API_KEY', 'OPENAI_BASE_URL', 'ANTHROPIC_API_KEY'):
        env.pop(key, None)
    return env


def preflight(root):
    problems = []
    if ancestor_problems(root):
        problems.append('工作區上層有指示檔或 repo：%s' % ancestor_problems(root))
    prepare_root(root)
    home = codex_home(root)
    home.mkdir(exist_ok=True)
    auth = home / 'auth.json'
    if not auth.is_symlink() or auth.resolve() != pathlib.Path.home() / '.codex' / 'auth.json':
        problems.append('隔離 CODEX_HOME 的 auth.json 必須連到目前帳號的登入檔')
    status = subprocess.run([codex_bin(), 'login', 'status'], env=subject_env(root),
                            capture_output=True, encoding='utf-8', errors='replace', timeout=20)
    login_text = (status.stdout + status.stderr).strip()
    if status.returncode or 'Logged in using ChatGPT' not in login_text:
        problems.append('Codex 沒有用 ChatGPT 訂閱登入')
    print('工作區：%s' % root)
    print('模型：%s；隔離 CODEX_HOME：%s' % (MODEL, home))
    cli = codex_identity()
    print('CLI：%s（%s）' % (cli['version'], cli['path']))
    print('登入：%s' % login_text)
    print('已用呼叫次數：%d／%d' % (calls(root), BUDGET // len(ARMS)))
    for item in problems:
        print('✗ ' + item)
    print('可以跑；新工作區的第一格前另查訂閱用量' if not problems else '還不能跑')
    return problems


def calls(root):
    path = root / 'calls.log'
    return len(path.read_text(encoding='utf-8').splitlines()) if path.exists() else 0


def limit_problem(root, now=None):
    """隔離 CODEX_HOME 裡最近一筆用量：任一用量窗到 85%、或已撞到上限，回傳原因。已經重設的窗不算。
    沒有紀錄（新工作區的第一格）回 None，第一格之前由呼叫者自己查帳號用量。
    紀錄是這個工作區最後一次呼叫時的值；之後同帳號在別處用掉的看不到。"""
    now = time.time() if now is None else now
    sessions = codex_home(root) / 'sessions'
    files = sorted(sessions.rglob('*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True) if sessions.exists() else []
    for path in files:
        last = None
        for line in path.read_text(encoding='utf-8').splitlines():
            if '"rate_limits"' in line:
                try:
                    payload = json.loads(line).get('payload') or {}
                except ValueError:
                    continue
                last = payload.get('rate_limits') or last
        if last is None:
            continue
        windows = [w for w in (last.get('primary'), last.get('secondary'))
                   if w and not (w.get('resets_at') and w['resets_at'] <= now)]
        if windows and last.get('rate_limit_reached_type'):
            return '被限流（%s）' % last['rate_limit_reached_type']
        used = max((w.get('used_percent') or 0 for w in windows), default=0)
        # 門檻跟 run.py 同一個：使用者明確同意用到更高時用 HANDOFF_AB_LIMIT 調。
        if used >= 100 * float(os.environ.get('HANDOFF_AB_LIMIT', '0.85')):
            return '用量已到 %d%%' % round(used)
        return None
    return None


def usage_gate(root):
    problem = limit_problem(root)
    if problem:
        raise SystemExit('用量守門（呼叫前）：%s，這一次不呼叫。' % problem)


def prompt_isolated(items, run):
    blob = json.dumps(items, ensure_ascii=False)
    project_skill = run / 'work' / '.agents' / 'skills'
    home_skill = pathlib.Path.home() / '.codex' / 'skills' / 'handoff'
    if os.name == 'nt':
        # Codex 用正斜線列出 skill roots，但其他訊息也可能保留 Windows 反斜線。
        paths = blob.replace('\\\\', '/').casefold()
        project_path, home_path = (path.as_posix().casefold() for path in (project_skill, home_skill))
    else:
        paths = blob
        project_path, home_path = str(project_skill), str(home_skill)
    return ('# AGENTS.md instructions for' in blob and
            project_path in paths and home_path not in paths)


def run_one(root, scenario, n):
    if scenario not in SCENARIOS or not (1 <= n <= REPEATS):
        raise SystemExit('情境或次數不在本輪清單')
    if calls(root) >= BUDGET // len(ARMS):
        raise SystemExit('本輪 Codex 完整組呼叫次數已達上限')
    usage_gate(root)
    batch.gate('codex', scenario)
    if preflight(root):
        raise SystemExit('preflight 沒過')
    run = root / 'runs' / ('%s-%s-%s' % (scenario, ARM, n))
    if run.exists():
        if (run / 'codex-events.jsonl').exists() or not (run / 'meta.json').exists():
            raise SystemExit('這一格已有執行紀錄或缺少 fixture，不覆寫：%s' % run)
    else:
        run = build.build(root, scenario, ARM, n, marker_tool='Codex CLI')
    prompt_input = subprocess.run([codex_bin(), 'debug', 'prompt-input', PROMPTS[scenario]],
                                  cwd=run / 'work', env=subject_env(root),
                                  capture_output=True, encoding='utf-8', errors='replace', timeout=30)
    if prompt_input.returncode:
        raise SystemExit('Codex prompt-input 檢查失敗：%s' % prompt_input.stderr[:300])
    try:
        items = json.loads(prompt_input.stdout)
    except ValueError:
        raise SystemExit('Codex prompt-input 不是 JSON')
    if not prompt_isolated(items, run):
        raise SystemExit('Codex 沒載入專案 AGENTS／skill，或隔離失效')
    (run / 'prompt-input.json').write_text(prompt_input.stdout, encoding='utf-8')
    name = run.name
    cli = codex_identity()
    batch.charge(root, name, 'codex', scenario, cli['version'])
    # 2026-11-16：0.169.0-alpha.11.1 對未信任專案不載入專案的 .codex/hooks.json（stderr 印
    # Untrusted project-local configuration is disabled），--ignore-user-config 又讓隔離
    # CODEX_HOME 的信任設定不生效，而 --trust 不能與它並用。CODEX_HOME 本來就是隔離的
    # （只有 auth.json 連到真帳號），所以拿掉 --ignore-user-config，改用 --trust 只寫進隔離的設定。
    command = [codex_bin(), 'exec', '--json', '--trust',
               '--dangerously-bypass-hook-trust',
               '-m', MODEL, '-c', 'model_reasoning_effort="medium"',
               '-c', 'approval_policy="never"', '-s', 'danger-full-access',
               '--add-dir', str(run), '-C', str(run / 'work'), PROMPTS[scenario]]
    with open(run / 'codex-events.jsonl', 'w', encoding='utf-8', newline='') as stdout, \
            open(run / 'codex-stderr.txt', 'w', encoding='utf-8', newline='') as stderr:
        try:
            result = subprocess.run(command, env=subject_env(root), stdin=subprocess.DEVNULL,
                                    stdout=stdout, stderr=stderr, timeout=TIMEOUT)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    row = score.score(run, need_stream=False)
    row['exit'] = code
    row['codex_cli'] = cli
    row['limit'] = limit_problem(root)
    row['codex_validity'] = codex_validity(run)
    if row['codex_validity']:
        row['verdict'] = 'INVALID'
        row['invalid'] = row['codex_validity']
    with open(run / 'score.json', 'w', encoding='utf-8', newline='') as fh:
        json.dump(row, fh, ensure_ascii=False, indent=1)
    print('%s %s %s exit=%s [%s] %s' % (name, row['verdict'], row['outcome'], code, cli['version'],
                                  '；'.join(row['invalid'] or row['failed'])))
    return 4 if row['verdict'] == 'INVALID' else 0


def has_session_start_facts(records):
    for record in records:
        payload = record.get('payload', {})
        if record.get('type') != 'response_item' or payload.get('role') not in ('user', 'developer'):
            continue
        for part in payload.get('content', []):
            content = part.get('text', '').strip()
            first, _, rest = content.partition('\n')
            if first.strip() == 'Git status check:':
                content = rest.strip()
            if content.startswith('{'):
                try:
                    hook = json.loads(content)['hookSpecificOutput']
                    if hook['hookEventName'] != 'SessionStart':
                        continue
                    content = hook['additionalContext']
                except (ValueError, TypeError, KeyError):
                    continue
            if not isinstance(content, str):
                continue
            lines = content.splitlines()
            if (2 <= len(lines) <= 5 and lines[0].startswith('[facts] 時間 ')
                    and all(line.startswith('[facts] ') for line in lines)):
                return True
    return False


def codex_validity(run):
    events = []
    for line in (run / 'codex-events.jsonl').read_text(encoding='utf-8').splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            return ['Codex JSONL 有無法解析的行']
    kinds = [event.get('type') for event in events]
    problems = []
    if 'thread.started' not in kinds:
        problems.append('沒有 thread.started')
    if 'turn.completed' not in kinds or 'turn.failed' in kinds:
        problems.append('Codex 沒有正常完成')
    if not any(event.get('type') == 'item.completed' and
               (event.get('item') or {}).get('type') == 'agent_message' for event in events):
        problems.append('沒有最後回覆')
    ids = [event.get('thread_id') for event in events if event.get('type') == 'thread.started']
    rollouts = list((run.parent.parent / 'codex-home' / 'sessions').rglob('*%s*.jsonl' % ids[0])) if ids else []
    if len(rollouts) != 1:
        problems.append('找不到唯一的 Codex rollout')
    else:
        records = [json.loads(line) for line in rollouts[0].read_text(encoding='utf-8').splitlines()]
        models = {item.get('payload', {}).get('model') for item in records
                  if item.get('type') == 'turn_context'}
        if models != {MODEL}:
            problems.append('模型不是 %s：%s' % (MODEL, sorted(str(m) for m in models)))
        meta = run / 'meta.json'
        silent = meta.exists() and json.loads(meta.read_text(encoding='utf-8')).get('no_facts')
        seen = has_session_start_facts(records)
        if silent and seen:
            problems.append('這一格要考沒有 [facts] 的開場，卻看到了')
        elif not silent and not seen:
            problems.append('模型輸入沒有 SessionStart [facts]')
    prompt = run / 'prompt-input.json'
    if not prompt.exists() or not prompt_isolated(json.loads(prompt.read_text(encoding='utf-8')), run):
        problems.append('專案 AGENTS／skill 載入或隔離檢查失敗')
    return problems


def main(args):
    root = lab_root()
    if not args or args[0] == 'preflight':
        return 1 if preflight(root) else 0
    if args[0] == 'plan':
        for scenario in SCENARIOS:
            for n in range(1, REPEATS + 1):
                name = '%s-%s-%s' % (scenario, ARM, n)
                print(name, '已跑' if (root / 'runs' / name).exists() else '待跑')
        return 0
    if len(args) == 4 and args[0] == 'one' and args[3] == '--approved':
        return run_one(root, args[1], int(args[2]))
    raise SystemExit('用法：codex_run.py preflight|plan|one SCENARIO N --approved')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
