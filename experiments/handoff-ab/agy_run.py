#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run or prepare handoff-ab v4 fixtures for Antigravity CLI and App Turbo.

用法：
  python3 -X utf8 agy_run.py preflight
  python3 -X utf8 agy_run.py prepare-app <情境> <第幾次> [--max-turns 8]
  python3 -X utf8 agy_run.py run <情境> <第幾次> [--max-turns 8] [--model MODEL]
  python3 -X utf8 agy_run.py score <run 目錄>

所有模型呼叫須先用 batch.py 登記批准批次（專用規則 8）；本檔在呼叫前檢查：
1. 批次登記與剩餘呼叫數（batch.py）
2. 是否有舊互動 CLI（antigravity -i／agy -i）可能覆寫共用 keyring（Q124）
3. `agy usage` 剩餘額度（任一窗已用達 85% 即停）
4. 從 `.agents/` 離線驗證計數 hook 路徑與超限攔截，避免誤設路徑白耗額度
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import batch
import build
import common
import score
from common import (PROMPTS, TIMEOUT, ancestor_problems, lab_root, prepare_root,
                    read, real_home, run_env, write_lf)

DEFAULT_MODEL = 'gemini-4-hydrogen-low'
DEFAULT_MAX_TURNS = 8
ARM = 'full'

COUNTER_SCRIPT = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
try:
    import fcntl
except ImportError:
    fcntl = None

state_path = pathlib.Path(sys.argv[1])
max_turns = int(sys.argv[2])
events_path = state_path.with_name(state_path.stem + '-events.jsonl')
lock_path = state_path.with_name(state_path.stem + '.lock')

try:
    event = json.load(sys.stdin)
except ValueError:
    event = {}
kind = event.get('hookEventName', '') if isinstance(event, dict) else ''

def update():
    count = 0
    if state_path.exists():
        try:
            count = int(state_path.read_text(encoding='utf-8').strip() or '0')
        except ValueError:
            count = 0
    reply = {}
    if kind == 'PreInvocation':
        count += 1
        state_path.write_text(str(count) + '\n', encoding='utf-8')
        if count > max_turns:
            reply = {'decision': 'deny', 'reason': 'turn limit %d reached' % max_turns}
    with events_path.open('a', encoding='utf-8') as out:
        rec = {'event': kind, 'turn': count}
        if reply:
            rec['limit'] = True
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return reply

if fcntl is not None:
    with lock_path.open('a+', encoding='utf-8') as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            reply = update()
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
else:
    reply = update()

print(json.dumps(reply))
'''


def agy_bin():
    found = shutil.which('agy')
    if not found:
        raise SystemExit('找不到 agy 執行檔')
    return found


def agy_identity():
    path = os.path.realpath(agy_bin())
    out = subprocess.run([path, '--version'], capture_output=True, encoding='utf-8',
                         errors='replace', timeout=20)
    return {'path': path, 'version': (out.stdout or out.stderr).strip() or 'unknown'}


def interactive_cli_processes(ps_output=None):
    """回傳可能覆寫 keyring 的互動式 Antigravity CLI 程序列（Q124）。"""
    if ps_output is None:
        if os.name == 'nt':
            return []
        res = subprocess.run(['ps', '-ax', '-o', 'args='], capture_output=True,
                             encoding='utf-8', errors='replace', timeout=10)
        ps_output = res.stdout or ''
    hits = []
    for line in ps_output.splitlines():
        s = line.strip()
        if re.search(r'(?:^|/)(?:antigravity|agy)\s+.*\B-i\b', s) or re.search(r'(?:^|/)(?:antigravity|agy)\s+-i(?:\s|$)', s):
            hits.append(s)
    return hits


def parse_usage_remaining(text):
    """從 `agy usage` 輸出解析所有剩餘百分比；無法解析或未登入回 None。"""
    if not text or re.search(r'not logged in|未登入|unauthenticated|login required', text, re.I):
        return None
    nums = [float(m.group(1)) for m in re.finditer(r'(\d+(?:\.\d+)?)\s*%', text)]
    return min(nums) if nums else None


def usage_limit_problem(usage_text, limit=None):
    """檢查剩餘額度是否已觸及上限（預設 85%，即剩餘 ≤ 15%）。"""
    limit = float(os.environ.get('HANDOFF_AB_LIMIT', '0.85')) if limit is None else limit
    rem = parse_usage_remaining(usage_text)
    if rem is None:
        return '無法從 agy usage 取得剩餘額度（可能未登入）'
    used_ratio = (100.0 - rem) / 100.0
    if used_ratio >= limit:
        return '額度已用 %.1f%%（剩餘 %.1f%%，門檻 %d%%）' % (used_ratio * 100, rem, round(limit * 100))
    return None


def latest_auth_account(log_dir=None):
    """從 ~/.gemini/antigravity-cli/log/ 讀取最新一筆 applyAuthResult 的帳號（Q124）。"""
    base = pathlib.Path(log_dir) if log_dir else pathlib.Path.home() / '.gemini' / 'antigravity-cli' / 'log'
    if not base.is_dir():
        return None
    files = sorted((p for p in base.iterdir() if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)
    pat = re.compile(r'applyAuthResult[^\n]*?([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})')
    for path in files[:10]:
        text = path.read_text(encoding='utf-8', errors='replace')
        matches = pat.findall(text)
        if matches:
            return matches[-1]
    return None


def attach_counter(run, max_turns):
    """在 run 目錄寫入計數腳本，並把獨立計數群組加入 work/.agents/hooks.json。
    使用工作區外絕對路徑並從 work/.agents/ 離線自測超限攔截，避免相對路徑寫錯。"""
    work = run / 'work'
    script = (run / 'count_case.py').resolve()
    state = (run / 'turns.txt').resolve()
    write_lf(script, COUNTER_SCRIPT)
    script.chmod(0o755)

    hooks_path = work / '.agents' / 'hooks.json'
    config = json.loads(read(hooks_path))
    py = sys.executable
    cmd = '"%s" -X utf8 "%s" "%s" %d' % (py, script, state, max_turns)
    handler = {'type': 'command', 'command': cmd, 'timeout': 10}
    config['handoff-ab-counter'] = {
        'enabled': True,
        'SessionStart': [handler],
        'PreInvocation': [handler],
        'PostInvocation': [handler],
        'Stop': [handler],
    }
    write_lf(hooks_path, json.dumps(config, ensure_ascii=False, indent=2) + '\n')
    # 測試計數群組不應污染工作樹，避免 [facts] 與 claim-first／tracked_clean 誤判
    subprocess.run(['git', '-C', str(work), 'update-index', '--assume-unchanged', '.agents/hooks.json'],
                   check=False, capture_output=True)
    verify_counter_from_agents_dir(work, script, max_turns)
    return script, state.with_name(state.stem + '-events.jsonl')


def verify_counter_from_agents_dir(work, script, max_turns):
    """模擬 Antigravity 從 work/.agents/ 執行計數器：前 max_turns 輪放行、第 max_turns+1 輪攔截。"""
    probe_state = script.parent / '.counter-probe.txt'
    probe_events = probe_state.with_name(probe_state.stem + '-events.jsonl')
    probe_lock = probe_state.with_name(probe_state.stem + '.lock')
    try:
        for i in range(1, max_turns + 2):
            res = subprocess.run(
                [sys.executable, '-X', 'utf8', str(script), str(probe_state), str(max_turns)],
                cwd=work / '.agents',
                input=json.dumps({'hookEventName': 'PreInvocation'}),
                capture_output=True, encoding='utf-8', timeout=10,
            )
            if res.returncode != 0:
                raise RuntimeError('計數器自測失敗（exit %d）：%s' % (res.returncode, res.stderr))
            reply = json.loads(res.stdout)
            if i <= max_turns and reply != {}:
                raise RuntimeError('第 %d 輪應放行，實際回覆 %s' % (i, reply))
            if i == max_turns + 1 and reply.get('decision') != 'deny':
                raise RuntimeError('第 %d 輪應攔截，實際回覆 %s' % (i, reply))
    finally:
        for p in (probe_state, probe_events, probe_lock):
            if p.exists():
                p.unlink()


def extract_stream_artifacts(stream_path, run):
    """從 agy --output-format stream-json 產出 reply.txt 與 tools.txt。"""
    replies, tools = [], []
    for line in read(stream_path).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        # agy 1.5.x stream-json：{"event": "result", "result": {"response": "..."}}
        if ev.get('event') == 'result' and isinstance(ev.get('result'), dict):
            resp = ev['result'].get('response')
            if isinstance(resp, str):
                replies.append(resp)
        elif ev.get('type') == 'result' and isinstance(ev.get('response'), str):
            replies.append(ev['response'])
        elif isinstance(ev.get('result'), str):
            replies.append(ev['result'])
        # agy 1.5.x step_update 工具事件（只記 DONE 避免 ACTIVE/DONE 重複）
        su = ev.get('step_update')
        if isinstance(su, dict) and su.get('step_type') == 'tool' and su.get('state') == 'DONE':
            info = su.get('tool_info')
            tools.append(json.dumps(info if isinstance(info, dict) else su, ensure_ascii=False))
            continue
        tool = ev.get('toolCall') or ev.get('tool_call')
        if isinstance(tool, dict):
            tools.append(json.dumps(tool, ensure_ascii=False))
        elif ev.get('type') in ('tool_use', 'tool_call'):
            tools.append(json.dumps(ev, ensure_ascii=False))
    write_lf(run / 'reply.txt', (replies[-1] if replies else '') + '\n')
    write_lf(run / 'tools.txt', '\n'.join(tools) + ('\n' if tools else ''))


def extract_denied_actions(stream_path):
    """從 agy stream-json 的 result 事件抽出 headless 自動拒絕的權限清單（1.6.0+）。"""
    if not stream_path.exists():
        return []
    denied = []
    for line in read(stream_path).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict) and ev.get('event') == 'result' and isinstance(ev.get('result'), dict):
            items = ev['result'].get('denied_actions')
            if isinstance(items, list):
                denied.extend(items)
    return denied


def build_cli_cmd(cli_path, prompt, model, *, leave_auto=False, settings=None,
                  dangerously_skip_permissions=False):
    """組裝 agy -p 命令；--leave-auto 等同離開 auto 沙箱並跳過權限詢問。"""
    cmd = [cli_path, '-p', prompt, '--output-format', 'stream-json', '--model', model]
    eff_settings = settings
    eff_skip = dangerously_skip_permissions
    if leave_auto:
        if eff_settings is None:
            eff_settings = '{"agentMode":""}'
        eff_skip = True
    if eff_settings:
        cmd.extend(['--settings', eff_settings])
    if eff_skip:
        cmd.append('--dangerously-skip-permissions')
    return cmd


def cli_run_env(root):
    """建立 agy CLI 的執行環境：真家目錄，Windows 同步 USERPROFILE 避免重建隔離 .gemini。"""
    env = run_env(root)
    home = real_home()
    env['HOME'] = home
    if os.name == 'nt':
        env['USERPROFILE'] = home
    return env


def summarize_events(events_path):
    counts = {'SessionStart': 0, 'PreInvocation': 0, 'PostInvocation': 0, 'Stop': 0, 'limit': 0}
    if not events_path.exists():
        return counts
    for line in read(events_path).splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        ev = rec.get('event')
        if ev in counts:
            counts[ev] += 1
        if rec.get('limit'):
            counts['limit'] += 1
    return counts


def preflight(root):
    problems = []
    if ancestor_problems(root):
        problems.append('工作區上層有指示檔或 repo：%s' % ancestor_problems(root))
    prepare_root(root)
    procs = interactive_cli_processes()
    if procs:
        problems.append('偵測到互動式 CLI 仍在執行（可能覆寫共用 keyring，Q124）：%s' % procs[0])
    cli = agy_identity()
    usage = subprocess.run([cli['path'], 'usage'], capture_output=True, encoding='utf-8',
                           errors='replace', timeout=20)
    usage_text = (usage.stdout + usage.stderr).strip()
    u_err = usage_limit_problem(usage_text)
    if u_err:
        problems.append(u_err)
    acct = latest_auth_account()
    print('工作區：%s' % root)
    print('CLI：%s（%s）' % (cli['version'], cli['path']))
    print('CLI 日誌最新帳號：%s' % (acct or '無紀錄'))
    print('agy usage：%s' % (usage_text.splitlines()[0] if usage_text else '無輸出'))
    for item in problems:
        print('✗ ' + item)
    print('可以跑' if not problems else '還不能跑')
    return problems


def _build_v4(root, scenario, n, marker_tool):
    """建置 v4 起點時暫時切換 build 的情境清單，避免在 import 階段改寫 HANDOFF_AB_ROUND 與其他測試互撞。"""
    old_s, old_a = build.SCENARIOS, build.ARMS
    build.SCENARIOS, build.ARMS = common.V4, (ARM,)
    try:
        return build.build(root, scenario, ARM, n, marker_tool=marker_tool)
    finally:
        build.SCENARIOS, build.ARMS = old_s, old_a


def prepare_app(root, scenario, n, max_turns):
    run = _build_v4(root, scenario, n, marker_tool='Antigravity App')
    meta_path = run / 'meta.json'
    meta = json.loads(read(meta_path))
    meta['can_rename'] = True
    meta['surface'] = 'antigravity-app'
    meta['max_turns'] = max_turns
    write_lf(meta_path, json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    _, events_path = attach_counter(run, max_turns)
    print('已備妥 App Turbo 起點：%s' % (run / 'work'))
    print('事件檔：%s（上限 %d 輪，已從 .agents/ 驗證）' % (events_path, max_turns))
    print('送出前請核對 Local Permissions=Turbo，結束後恢復 Request Review。')
    print('提示：\n%s' % PROMPTS[scenario])
    return run


def usage_gate(cli=None):
    """呼叫模型前檢查 `agy usage` 剩餘額度，任一窗已用達 85% 即停。"""
    cli = cli or agy_identity()
    usage = subprocess.run([cli['path'], 'usage'], capture_output=True, encoding='utf-8',
                           errors='replace', timeout=20)
    usage_text = (usage.stdout + usage.stderr).strip()
    err = usage_limit_problem(usage_text)
    if err:
        raise SystemExit('用量守門：' + err)
    return usage_text


def run_cli_cell(root, scenario, n, max_turns, model, batch_id=None,
                 leave_auto=False, settings=None, dangerously_skip_permissions=False):
    problems = preflight(root)
    if problems:
        raise SystemExit('前置檢查未通過：' + '；'.join(problems))
    if batch_id:
        os.environ['HANDOFF_AB_PURPOSE'] = batch_id
    batch.gate('antigravity-cli', scenario)
    cli = agy_identity()
    usage_gate(cli)
    acct_before = latest_auth_account()
    run = _build_v4(root, scenario, n, marker_tool='Antigravity CLI')
    meta_path = run / 'meta.json'
    meta = json.loads(read(meta_path))
    meta['can_rename'] = False
    meta['surface'] = 'antigravity-cli'
    meta['cli_version'] = cli['version']
    meta['permission_mode'] = 'leave-auto' if leave_auto else ('custom' if (settings or dangerously_skip_permissions) else 'auto')
    meta['max_turns'] = max_turns
    meta['model'] = model
    write_lf(meta_path, json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    _, events_path = attach_counter(run, max_turns)

    env = cli_run_env(root)
    batch.charge(root, '%s-%s-%s' % (scenario, ARM, n), 'antigravity-cli', scenario, model)
    cmd = build_cli_cmd(cli['path'], PROMPTS[scenario], model,
                        leave_auto=leave_auto, settings=settings,
                        dangerously_skip_permissions=dangerously_skip_permissions)
    stream_path = run / 'stream.jsonl'
    res = subprocess.run(cmd, cwd=run / 'work', env=env, capture_output=True,
                         encoding='utf-8', errors='replace', timeout=TIMEOUT)
    write_lf(stream_path, res.stdout or '')
    write_lf(run / 'stderr.txt', res.stderr or '')
    extract_stream_artifacts(stream_path, run)
    denied = extract_denied_actions(stream_path)
    acct_after = latest_auth_account()
    events = summarize_events(events_path)
    row = score.score(run, need_stream=False)
    print('exit=%d cli=%s mode=%s model=%s acct=%s→%s events=%s' % (
        res.returncode, cli['version'], meta['permission_mode'], model, acct_before, acct_after, events))
    print('verdict=%s failed=%s' % (row['verdict'], row['failed']))
    if denied:
        print('⚠ headless 權限自動拒絕（環境阻擋，非受測者判斷失敗）：%s' % denied)
    if acct_before and acct_after and acct_before != acct_after:
        print('✗ 警告：執行前後帳號不同（%s → %s），結果不可混計（Q124）' % (acct_before, acct_after))
    return row


def score_run(run_dir):
    run = pathlib.Path(run_dir)
    events = summarize_events(run / 'turns-events.jsonl')
    denied = extract_denied_actions(run / 'stream.jsonl')
    row = score.score(run, need_stream=False)
    meta = json.loads(read(run / 'meta.json'))
    if meta.get('surface') == 'antigravity-app' and not (run / 'reply.txt').exists():
        # App 沒有串流檔，回覆只在畫面上；不存成 reply.txt，回覆類檢查（session 行等）一律落空
        row['invalid'] = row['invalid'] + ['App 格沒有 reply.txt：先把 App 的最後回覆原文存成 reply.txt 再評']
        row['verdict'] = 'INVALID'
    print('events=%s' % events)
    print('verdict=%s failed=%s' % (row['verdict'], row['failed']))
    if denied:
        print('⚠ headless 權限自動拒絕（環境阻擋）：%s' % denied)
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(description='Antigravity handoff-ab 工具')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('preflight')

    p_app = sub.add_parser('prepare-app')
    p_app.add_argument('scenario')
    p_app.add_argument('n')
    p_app.add_argument('--max-turns', type=int, default=DEFAULT_MAX_TURNS)

    p_run = sub.add_parser('run')
    p_run.add_argument('scenario')
    p_run.add_argument('n')
    p_run.add_argument('--max-turns', type=int, default=DEFAULT_MAX_TURNS)
    p_run.add_argument('--model', default=DEFAULT_MODEL)
    p_run.add_argument('--batch', dest='batch_id', default=None)
    p_run.add_argument('--leave-auto', action='store_true',
                       help='離開 auto 沙箱（等同 --settings \'{"agentMode":""}\' --dangerously-skip-permissions）')
    p_run.add_argument('--settings', default=None, help='傳給 agy --settings 的 JSON 字串或檔案路徑')
    p_run.add_argument('--dangerously-skip-permissions', action='store_true',
                       help='傳給 agy --dangerously-skip-permissions')

    p_score = sub.add_parser('score')
    p_score.add_argument('run_dir')

    args = ap.parse_args(argv)
    root = lab_root()
    if args.cmd == 'preflight':
        return 1 if preflight(root) else 0
    if args.cmd == 'prepare-app':
        prepare_app(root, args.scenario, args.n, args.max_turns)
        return 0
    if args.cmd == 'run':
        run_cli_cell(root, args.scenario, args.n, args.max_turns, args.model, batch_id=args.batch_id,
                     leave_auto=args.leave_auto, settings=args.settings,
                     dangerously_skip_permissions=args.dangerously_skip_permissions)
        return 0
    if args.cmd == 'score':
        row = score_run(args.run_dir)
        return 0 if row['verdict'] == 'PASS' else 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
